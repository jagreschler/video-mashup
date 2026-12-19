from pathlib import Path

from video_mashup.commands.read_frame_thumbnail import ReadFrameThumbnail
from video_mashup.commands.write_candidates_report import WriteCandidatesReport
from video_mashup.presenters.render_preview_html import RenderPreviewHtml
from video_mashup.queries.find_preview_clips import FindPreviewClips
from video_mashup.queries.find_project_files import FindProjectFiles
from video_mashup.queries.read_project_file import ReadProjectFile
from video_mashup.value_objects.preview_clip import PreviewClip
from video_mashup.value_objects.preview_mashup import PreviewMashup
from video_mashup.value_objects.project_shot import ProjectShot


class PreviewMashups:
    def call(self, *, path: str, output_path: str) -> int:
        projects = self._projects(path=path)
        mashups = []
        for project_path in projects:
            mashups.append(self._mashup(project_path=project_path))
        renderer = RenderPreviewHtml()
        html = renderer.call(mashups=tuple(mashups))
        writer = WriteCandidatesReport()
        writer.call(path=output_path, html=html)
        return len(mashups)

    def _projects(self, *, path: str) -> tuple[str, ...]:
        target = Path(path).expanduser()
        if target.is_dir() is True:
            finder = FindProjectFiles()
            return finder.call(folder=str(target))
        return (str(target),)

    def _mashup(self, *, project_path: str) -> PreviewMashup:
        reader = ReadProjectFile()
        shots = reader.call(path=project_path)
        song_name = reader.song_name(path=project_path)
        project = Path(project_path)
        duration = 0.0
        names: list[str] = []
        seen: set[str] = set()
        for shot in shots:
            duration = duration + shot.duration_seconds
            video = Path(shot.video_path)
            if video.name not in seen:
                seen.add(video.name)
                names.append(video.name)
        clips = self._clips(shots=shots)
        return PreviewMashup(
            name=project.name, xml_name=f"{project.stem}.xml", song_name=song_name,
            clip_count=len(shots), duration_seconds=round(duration, 3),
            video_names=tuple(names), clips=clips,
        )

    def _clips(self, *, shots: tuple[ProjectShot, ...]) -> tuple[PreviewClip, ...]:
        finder = FindPreviewClips()
        indexes = finder.call(shots=shots)
        reader = ReadFrameThumbnail()
        clips = []
        for index in indexes:
            shot = shots[index]
            midpoint = (shot.in_seconds + shot.out_seconds) / 2.0
            thumbnail = reader.call(path=shot.video_path, time=midpoint, width=240)
            video = Path(shot.video_path)
            clips.append(
                PreviewClip(
                    index=index + 1, video_name=video.name,
                    duration_seconds=shot.duration_seconds, thumbnail=thumbnail,
                )
            )
        return tuple(clips)
