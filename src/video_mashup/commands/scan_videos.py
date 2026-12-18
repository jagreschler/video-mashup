from pathlib import Path

from video_mashup.commands.sample_video_frames import SampleVideoFrames
from video_mashup.commands.write_frame_index import WriteFrameIndex
from video_mashup.queries.find_video_files import FindVideoFiles
from video_mashup.value_objects.frame_index import FrameIndex
from video_mashup.value_objects.video_frames import VideoFrames


class ScanVideos:
    def call(self, *, folder: str, sample_fps: float, output: str) -> FrameIndex:
        finder = FindVideoFiles()
        relative_paths = finder.call(folder=folder)
        videos = self._scan_each(
            folder=folder,
            relative_paths=relative_paths,
            sample_fps=sample_fps,
        )
        index = FrameIndex(
            folder=folder,
            sample_fps=sample_fps,
            videos=tuple(videos),
        )
        writer = WriteFrameIndex()
        writer.call(index=index, output=output)
        return index

    def _scan_each(
        self,
        *,
        folder: str,
        relative_paths: tuple[str, ...],
        sample_fps: float,
    ) -> list[VideoFrames]:
        sampler = SampleVideoFrames()
        root = Path(folder)
        videos: list[VideoFrames] = []
        for relative_path in relative_paths:
            full_path = root / relative_path
            video = sampler.call(
                path=str(full_path),
                relative_path=relative_path,
                sample_fps=sample_fps,
            )
            videos.append(video)
        return videos
