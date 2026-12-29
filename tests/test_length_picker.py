import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import (
    QAbstractSpinBox, QApplication, QLabel, QPushButton, QRadioButton, QSpinBox, QWidget,
)
from video_mashup.views.length_picker import LengthPicker
from video_mashup.views.shape_choice import ShapeChoice


def test_shape_choice_keeps_one_orientation_checked() -> None:
    _app()
    host = QWidget()
    music = ShapeChoice(landscape_name="landscape", portrait_name="portrait")
    seamless = ShapeChoice(landscape_name="seamless_landscape", portrait_name="seamless_portrait")
    music.setParent(host)
    seamless.setParent(host)
    landscape = music.findChild(QRadioButton, "landscape")
    portrait = music.findChild(QRadioButton, "portrait")
    seamless_landscape = seamless.findChild(QRadioButton, "seamless_landscape")
    seamless_portrait = seamless.findChild(QRadioButton, "seamless_portrait")
    assert landscape.isChecked() is True
    assert portrait.isChecked() is False
    portrait.click()
    assert portrait.isChecked() is True
    assert landscape.isChecked() is False
    landscape.click()
    assert landscape.isChecked() is True
    assert portrait.isChecked() is False
    seamless_portrait.click()
    assert seamless_portrait.isChecked() is True
    assert seamless_landscape.isChecked() is False
    assert landscape.isChecked() is True
    assert portrait.isChecked() is False
    both_music = landscape.isChecked() is True and portrait.isChecked() is True
    both_seamless = seamless_landscape.isChecked() is True and seamless_portrait.isChecked() is True
    assert both_music is False
    assert both_seamless is False
    orientation_label = None
    for label in music.findChildren(QLabel):
        if label.text() == "Orientation":
            orientation_label = label
    assert orientation_label is None


def test_length_picker_defaults_presets_and_custom_seconds() -> None:
    _app()
    picker = LengthPicker()
    box = picker.findChild(QSpinBox, "seamless_length")
    assert picker.seconds() == 30.0
    assert box.value() == 30
    assert box.buttonSymbols() == QAbstractSpinBox.ButtonSymbols.NoButtons
    length_label = None
    for label in picker.findChildren(QLabel):
        if label.text() == "Length":
            length_label = label
    assert length_label is None
    _click_preset(picker=picker, seconds=30)
    assert box.value() == 30
    assert picker.seconds() == 30.0
    _click_preset(picker=picker, seconds=60)
    assert box.value() == 60
    assert picker.seconds() == 60.0
    _click_preset(picker=picker, seconds=90)
    assert box.value() == 90
    assert picker.seconds() == 90.0
    _click_preset(picker=picker, seconds=120)
    assert box.value() == 120
    assert picker.seconds() == 120.0
    picker.set_seconds(seconds=45)
    assert box.value() == 45
    assert picker.seconds() == 45.0
    box.setValue(45)
    assert picker.seconds() == 45.0


def _click_preset(*, picker: LengthPicker, seconds: int) -> None:
    name = f"length_preset_{seconds}"
    button = picker.findChild(QPushButton, name)
    button.click()


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
