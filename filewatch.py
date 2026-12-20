"""Compare files in the local test_folder with a saved set of hashes."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / "test_folder"


def hash_file(path, algorithm="sha256"):
    """Read binary data in small chunks, returning a hexadecimal digest."""
    digest = hashlib.new(algorithm)
    with open(path, "rb") as stream:
        while chunk := stream.read(4096):
            digest.update(chunk)
    return digest.hexdigest()


def scan(folder, algorithm):
    hashes = {}
    errors = set()
    if folder.is_symlink() or folder.resolve() != folder:
        raise OSError("Use a local test_folder, not a link.")
    for path in sorted(folder.iterdir()):
        try:
            if path.is_symlink() or not path.is_file():
                continue
            hashes[path.name] = hash_file(path, algorithm)
        except OSError as error:
            errors.add(path.name)
            print(f"UNREADABLE  {path.name}: {error.strerror}")
    return hashes, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--algorithm", choices=["sha256", "sha1"], default="sha256")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--save", action="store_true", help="Create a new baseline")
    mode.add_argument("--check", action="store_true", help="Compare with baseline")
    args = parser.parse_args()
    baseline = ROOT / f"baseline-{args.algorithm}.json"
    print(f"FileWatch  |  {args.algorithm.upper()}  |  test_folder")
    try:
        hashes, errors = scan(FOLDER, args.algorithm)
        previous = {}
        if args.check:
            if not baseline.exists():
                print("No baseline yet. Run with --save first.")
                return 1
            previous = json.loads(baseline.read_text(encoding="utf-8"))
            if not isinstance(previous, dict):
                raise ValueError("Invalid baseline.")
        matched = 0
        for name, value in hashes.items():
            status = "HASH"
            if args.check:
                if name not in previous:
                    status = "NEW"
                elif previous[name] == value:
                    status = "SAME"
                    matched += 1
                else:
                    status = "CHANGED"
                    print(f"{'BEFORE':9}{name:15}{previous[name]}")
            print(f"{status:9}{name:15}{value}")
        if args.check:
            for name in sorted(previous.keys() - hashes.keys() - errors):
                print(f"MISSING  {name}")
            print(f"{matched} of {len(previous)} original files match.")
        if args.save:
            if errors or not hashes:
                print("Cannot save an incomplete or empty baseline.")
                return 1
            with baseline.open("x", encoding="utf-8") as output:
                json.dump(hashes, output, indent=2)
            print(f"Saved {len(hashes)} hashes to {baseline.name}")
        elif not hashes:
            print("No readable files found.")
        return int(bool(errors) or (args.check and previous != hashes))
    except FileExistsError:
        print("Baseline already exists. Use --check or move the old baseline first.")
    except (OSError, ValueError) as error:
        print(f"Cannot complete scan: {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
