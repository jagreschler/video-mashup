from pathlib import Path

from video_mashup.commands.probe_video_metadata import ProbeVideoMetadata
from video_mashup.commands.write_timeline_xml import WriteTimelineXml
from video_mashup.presenters.render_fcp_xml import RenderFcpXml
from video_mashup.queries.read_project_file import ReadProjectFile
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.value_objects.export_result import ExportResult
from video_mashup.value_objects.project_shot import ProjectShot


class ExportTimeline:
    def call(
        self,
        *,
        project_path: str,
        output_path: str,
        fps: int,
        name: str,
        db_path: str | None = None,
    ) -> ExportResult:
        reader = ReadProjectFile()
        shots = reader.call(path=project_path)
        probe = ProbeVideoMetadata()
        metadata = probe.call(shots=shots, sequence_fps=fps)
        renderer = RenderFcpXml()
        xml = renderer.call(shots=shots, metadata=metadata, fps=fps, name=name)
        writer = WriteTimelineXml()
        writer.call(path=output_path, xml=xml)
        if db_path is not None:
            history = MashupHistory(path=db_path)
            project = str(Path(project_path).expanduser().resolve())
            xml_path = str(Path(output_path).expanduser().resolve())
            history.update_xml(project_path=project, xml_path=xml_path)
        total_seconds = 0.0
        for shot in shots:
            total_seconds = total_seconds + shot.duration_seconds
        return ExportResult(
            shot_count=len(shots),
            duration_seconds=round(total_seconds, 3),
            duration_frames=self._frames(shots=shots, fps=fps),
            fps=fps,
            output_path=output_path,
        )

    def _frames(self, *, shots: tuple[ProjectShot, ...], fps: int) -> int:
        cursor = 0
        for shot in shots:
            in_frame = int(round(shot.in_seconds * fps))
            out_frame = int(round(shot.out_seconds * fps))
            if out_frame <= in_frame:
                out_frame = in_frame + 1
            cursor = cursor + (out_frame - in_frame)
        return cursor
