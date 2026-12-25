class FormatAmount:
    def call(self, *, count: int, singular: str, plural: str) -> str:
        if count == 1:
            return f"1 {singular}"
        return f"{count} {plural}"
