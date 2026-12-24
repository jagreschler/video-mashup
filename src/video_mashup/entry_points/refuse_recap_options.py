import sys


class RefuseRecapOptions:
    def call(self, *, recap_length: float | None, song: str | None, pairs_dir: str | None) -> None:
        if recap_length is None:
            return
        if song is None:
            print("--recap-length needs --song", file=sys.stderr)
            raise SystemExit(1)
        if recap_length <= 0:
            print("--recap-length must be greater than 0", file=sys.stderr)
            raise SystemExit(1)
        if pairs_dir is not None:
            print("--recap-length cannot be combined with --pairs-dir", file=sys.stderr)
            raise SystemExit(1)
