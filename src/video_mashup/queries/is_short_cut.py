class IsShortCut:
    def call(self, *, duration: float, photo_under: float) -> bool:
        if duration + 0.0005 < photo_under:
            return True
        return False
