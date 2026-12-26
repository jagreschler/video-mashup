def video_linked_song_xml() -> str:
    quiet = (
        "<clipitem id=\"quiet-a\"><start>0</start><end>900</end></clipitem>"
        "<clipitem id=\"quiet-b\"><start>900</start><end>2340</end></clipitem>"
    )
    songs = []
    start = 0
    index = 0
    while index < 20:
        end = start + 117
        songs.append(f"<clipitem id=\"song-{index}\"><start>{start}</start><end>{end}</end></clipitem>")
        start = end
        index = index + 1
    song_body = "".join(songs)
    linked = []
    videos = []
    clip = 0
    while clip < 4:
        audio_id = f"linked-audio-{clip}"
        video_id = f"video-{clip}"
        begin = clip * 585
        finish = begin + 585
        linked.append(
            f"<clipitem id=\"{audio_id}\"><start>{begin}</start><end>{finish}</end>"
            f"<link><linkclipref>{video_id}</linkclipref><mediatype>video</mediatype></link></clipitem>"
        )
        videos.append(
            f"<clipitem id=\"{video_id}\"><start>{begin}</start><end>{finish}</end>"
            f"<link><linkclipref>{audio_id}</linkclipref><mediatype>audio</mediatype></link></clipitem>"
        )
        clip = clip + 1
    linked_body = "".join(linked)
    video_body = "".join(videos)
    return (
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media>"
        f"<video><track>{video_body}</track></video>"
        f"<audio><track>{quiet}</track><track>{song_body}</track><track>{linked_body}</track></audio>"
        "</media></sequence></xmeml>"
    )
