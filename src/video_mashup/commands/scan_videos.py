from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.copy_stored_video import CopyStoredVideo
from video_mashup.commands.sample_video_frames import SampleVideoFrames
from video_mashup.queries.find_identical_stored_video import FindIdenticalStoredVideo
from video_mashup.queries.find_same_size_videos import FindSameSizeVideos
from video_mashup.queries.find_video_files import FindVideoFiles
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.save_video_frames import SaveVideoFrames
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.scan_result import ScanResult
from video_mashup.value_objects.video_frames import VideoFrames


class ScanVideos:
    def call(
        self, *, folder: str, sample_fps: float, db_path: str, group: str | None = None, progress=None,
    ) -> ScanResult:
        finder = FindVideoFiles()
        relative_paths = finder.call(folder=folder)
        store = FingerprintStore(path=db_path)
        with store:
            scanned, cached, copied, resolved_paths = self._scan_each(
                folder=folder, relative_paths=relative_paths, sample_fps=sample_fps,
                store=store, group=group, progress=progress,
            )
            frames_stored = store.frame_count_for(paths=tuple(resolved_paths))
            stored_path = store.resolved_path()
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path, folder=folder)
        return ScanResult(
            scanned=scanned, cached=cached, copied=copied,
            frames_stored=frames_stored, db_path=stored_path,
        )

    def _scan_each(
        self, *, folder: str, relative_paths: tuple[str, ...], sample_fps: float,
        store: FingerprintStore, group: str | None, progress=None,
    ) -> tuple[int, int, int, list[str]]:
        sampler = SampleVideoFrames()
        root = Path(folder)
        scanned = 0
        cached = 0
        copied = 0
        resolved_paths: list[str] = []
        total = len(relative_paths)
        index = 0
        for relative_path in relative_paths:
            index = index + 1
            if progress is not None:
                progress(index, total, relative_path)
            full_path = root / relative_path
            resolved = str(full_path.resolve())
            resolved_paths.append(resolved)
            stat = full_path.stat()
            existing = store.find_video(path=resolved)
            unchanged = self._unchanged(
                existing=existing,
                file_size=stat.st_size,
                mtime_ns=stat.st_mtime_ns,
                sample_fps=sample_fps,
            )
            if unchanged is True:
                cached = cached + 1
                if group is not None:
                    if existing is not None:
                        if existing.group != group:
                            store.update_group(path=resolved, group=group)
                continue
            lookup = FindSameSizeVideos(store=store)
            same_size_videos = lookup.call(path=resolved, file_size=stat.st_size)
            finder = FindIdenticalStoredVideo()
            source = finder.call(
                path=resolved, sample_fps=sample_fps, videos=same_size_videos,
            )
            if source is not None:
                copier = CopyStoredVideo()
                copier.call(
                    store=store, source=source, path=resolved, file_size=stat.st_size,
                    mtime_ns=stat.st_mtime_ns, group=group,
                )
                copied = copied + 1
                continue
            video = sampler.call(
                path=str(full_path),
                relative_path=relative_path,
                sample_fps=sample_fps,
            )
            self._store_video(
                store=store,
                resolved=resolved,
                file_size=stat.st_size,
                mtime_ns=stat.st_mtime_ns,
                sample_fps=sample_fps,
                video=video,
            )
            store.update_group(path=resolved, group=group)
            scanned = scanned + 1
        return scanned, cached, copied, resolved_paths

    def _unchanged(
        self,
        *,
        existing: CachedVideo | None,
        file_size: int,
        mtime_ns: int,
        sample_fps: float,
    ) -> bool:
        if existing is None:
            return False
        if existing.file_size != file_size:
            return False
        if existing.mtime_ns != mtime_ns:
            return False
        if existing.sample_fps != sample_fps:
            return False
        return True

    def _store_video(
        self,
        *,
        store: FingerprintStore,
        resolved: str,
        file_size: int,
        mtime_ns: int,
        sample_fps: float,
        video: VideoFrames,
    ) -> None:
        saver = SaveVideoFrames()
        saver.call(
            store=store,
            path=resolved,
            file_size=file_size,
            mtime_ns=mtime_ns,
            fps=video.fps,
            duration=video.duration,
            sample_fps=sample_fps,
            frames=video.frames,
            width=video.width,
            height=video.height,
        )
