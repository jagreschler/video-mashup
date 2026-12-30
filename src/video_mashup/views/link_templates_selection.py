from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.views.link_template_fields import current_template_text, selected_template_name


def link_selection_text(*, db_path: str, templates) -> str | None:
    template_name = selected_template_name(templates=templates)
    if template_name is None:
        return None
    store = SongTemplateStore(path=db_path)
    template = store.find(name=template_name)
    if template is None:
        return None
    library = SongLibrary(path=db_path)
    song = library.find_by_id(song_id=template.song_id)
    current_text = current_template_text(song=song)
    return current_text
