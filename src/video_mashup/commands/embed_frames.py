import cv2
import numpy as np

_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class EmbedFrames:
    def __init__(self) -> None:
        self._model = None
        self._device = None
        self._torch = None

    def call(self, *, frames: list[np.ndarray]) -> list[bytes]:
        self._load()
        batch = self._preprocess(frames=frames)
        torch = self._torch
        cpu_tensor = torch.from_numpy(batch)
        tensor = cpu_tensor.to(self._device)
        with torch.no_grad():
            outputs = self._model(pixel_values=tensor)
            tokens = outputs.last_hidden_state[:, 0, :]
            normalized = self._normalize(tokens=tokens)
        detached = normalized.detach()
        host_tensor = detached.cpu()
        host = host_tensor.numpy()
        half = host.astype(np.float16)
        payloads: list[bytes] = []
        for row in half:
            payloads.append(row.tobytes())
        return payloads

    def _load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModel

        if torch.backends.mps.is_available() is True:
            device = "mps"
        else:
            device = "cpu"
        model = AutoModel.from_pretrained("facebook/dinov2-small")
        model.eval()
        model.to(device)
        self._torch = torch
        self._device = device
        self._model = model

    def _preprocess(self, *, frames: list[np.ndarray]) -> np.ndarray:
        tensors: list[np.ndarray] = []
        for frame in frames:
            resized = cv2.resize(frame, (224, 224), interpolation=cv2.INTER_AREA)
            rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            floats = rgb.astype(np.float32)
            scaled = floats / 255.0
            normalized = (scaled - _MEAN) / _STD
            chw = np.transpose(normalized, (2, 0, 1))
            tensors.append(chw)
        stacked = np.stack(tensors, axis=0)
        return stacked.astype(np.float32)

    def _normalize(self, *, tokens):
        torch = self._torch
        norms = torch.linalg.norm(tokens, dim=1, keepdim=True)
        safe = torch.clamp(norms, min=1e-12)
        return tokens / safe
