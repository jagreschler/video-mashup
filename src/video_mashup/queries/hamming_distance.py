class HammingDistance:
    def call(self, *, left: str, right: str) -> int:
        difference = int(left, 16) ^ int(right, 16)
        return difference.bit_count()
