from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap


class PreviewThumbnailIcon:
    def placeholder(self) -> QIcon:
        canvas = self._canvas()
        icon = QIcon(canvas)
        return icon

    def from_jpeg(self, *, payload: bytes) -> QIcon | None:
        image = QImage.fromData(payload, "JPEG")
        empty = image.isNull()
        if empty is True:
            return None
        pixmap = QPixmap.fromImage(image)
        scaled = pixmap.scaled(
            160, 90, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
        )
        canvas = self._canvas()
        painter = QPainter(canvas)
        left = (160 - scaled.width()) // 2
        top = (90 - scaled.height()) // 2
        painter.drawPixmap(left, top, scaled)
        painter.end()
        icon = QIcon(canvas)
        return icon

    def _canvas(self) -> QPixmap:
        canvas = QPixmap(160, 90)
        fill = QColor(32, 32, 32)
        canvas.fill(fill)
        return canvas
