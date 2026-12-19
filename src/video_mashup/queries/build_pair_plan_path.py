from pathlib import Path


class BuildPairPlanPath:
    def call(
        self,
        *,
        folder: str,
        path_a: str,
        path_b: str,
        used: tuple[str, ...],
    ) -> str:
        file_a = Path(path_a)
        file_b = Path(path_b)
        stem_a = file_a.stem
        stem_b = file_b.stem
        base = f"{stem_a}__{stem_b}.json"
        name = base
        suffix = 2
        while name in used:
            name = f"{stem_a}__{stem_b}-{suffix}.json"
            suffix = suffix + 1
        output = Path(folder) / name
        return str(output)
