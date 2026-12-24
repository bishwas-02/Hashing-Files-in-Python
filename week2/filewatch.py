"""Week 2: compare the contents of test_folder against a trusted snapshot."""
import argparse
import hashlib
import json
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(4096):
            digest.update(chunk)
    return digest.hexdigest()


def stop_scan(error):
    # Don't report inaccessible folders as deleted.
    raise error


def snapshot(folder):
    if folder.is_symlink() or folder.resolve() != folder.absolute():
        raise ValueError("Use a local test folder without links.")
    files = {}
    for directory, dirs, names in os.walk(folder, onerror=stop_scan):
        base = Path(directory)
        dirs[:] = [d for d in dirs if (base / d).resolve() == (base / d).absolute()]
        for name in sorted(names):
            path = base / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                continue
            digest = hash_file(path)
            after = path.stat()
            if (info.st_size, info.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError(f"File changed during scan. Retry: {name}")
            files[path.relative_to(folder).as_posix()] = {
                "sha256": digest,
                "size": info.st_size,
                "mtime": datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(),
            }
    return files


def compare(old, new):
    shared = old.keys() & new.keys()
    return {
        "Added": sorted(new.keys() - old.keys()),
        "Modified": sorted(p for p in shared if old[p]["sha256"] != new[p]["sha256"]),
        "Deleted": sorted(old.keys() - new.keys()),
    }


def describe(entry):
    return f"{entry['size']} bytes | {entry['mtime']} | {entry['sha256'][:12]}..."


def report(old, new):
    changes = compare(old, new)
    if not any(changes.values()):
        print(f"No changes detected. {len(new)} files checked.")
        return 0
    for category, names in changes.items():
        print(f"{category} ({len(names)})")
        for name in names:
            print(f"  {name}")
            if name in old:
                print("    Before", describe(old[name]))
            if name in new:
                print("    After ", describe(new[name]))
    return 1


def load_baseline(path):
    if not path.exists():
        raise ValueError("Missing baseline.json. Run the baseline command first.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    for item in data.values():
        if not (isinstance(item, dict)
                and isinstance(item.get("sha256"), str)
                and re.fullmatch("[0-9a-f]{64}", item["sha256"])
                and type(item.get("size")) is int and item["size"] >= 0
                and isinstance(item.get("mtime"), str)):
            raise ValueError("Invalid file record in baseline.json.")
        datetime.fromisoformat(item["mtime"])
    return data


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["baseline", "check"])
    args = parser.parse_args(argv)
    target = root / "baseline.json"
    try:
        if args.command == "baseline":
            files = snapshot(root / "test_folder")
            with target.open("x", encoding="utf-8") as output:
                json.dump(files, output, indent=2, sort_keys=True)
            print(f"Saved {len(files)} files to baseline.json")
            for name in sorted(files):
                print(f"  {name:22} {files[name]['sha256'][:12]}...")
            return 0
        return report(load_baseline(target), snapshot(root / "test_folder"))
    except FileExistsError:
        print("Baseline already exists. Move it aside before creating a new one.")
    except (OSError, ValueError) as error:
        print(f"Error: {error}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
