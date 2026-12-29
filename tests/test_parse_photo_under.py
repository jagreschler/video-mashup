from video_mashup.queries.parse_photo_under import ParsePhotoUnder


def test_parse_photo_under_accepts_a_positive_number() -> None:
    parser = ParsePhotoUnder()
    parsed = parser.call(text="4")
    assert parsed == 4.0
    decimal = parser.call(text=" 2.5 ")
    assert decimal == 2.5


def test_parse_photo_under_rejects_non_positive_and_non_numeric_text() -> None:
    parser = ParsePhotoUnder()
    assert parser.call(text="0") is None
    assert parser.call(text="-1") is None
    assert parser.call(text="abc") is None
    assert parser.call(text="") is None
    assert parser.call(text="  ") is None
