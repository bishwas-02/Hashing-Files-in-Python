"""Run both checks and three file changes in an isolated temporary folder."""
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from filewatch import ROOT, main


def demo():
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        folder = copytree(ROOT / "test_folder", root / "test_folder", symlinks=True)
        if main(["baseline"], root) != 0 or main(["check"], root) != 0:
            return 2
        if any(path.is_symlink() for path in folder.rglob("*")):
            print("Please use the original sample files without links.")
            return 2
        (folder / "docs/new.txt").write_bytes(b"New file")
        (folder / "docs/version.txt").write_bytes(b"Version 2")
        (folder / "old.txt").unlink()
        print("Checking the temporary copy after three edits...")
        return 0 if main(["check"], root) == 1 else 2


if __name__ == "__main__":
    raise SystemExit(demo())
