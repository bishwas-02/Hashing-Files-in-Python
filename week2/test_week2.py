import hashlib
import json
import os
from unittest.mock import patch

if __package__:
    from .filewatch import compare, main, snapshot
else:
    from filewatch import compare, main, snapshot


def setup_folder(tmp_path):
    folder = tmp_path / "test_folder"
    (folder / "docs").mkdir(parents=True)
    (folder / "docs/a.txt").write_bytes(b"abc")
    return folder


def test_relative_paths_and_metadata(tmp_path):
    setup_folder(tmp_path)
    assert main(["baseline"], tmp_path) == 0
    data = json.loads((tmp_path / "baseline.json").read_text())
    assert list(data) == ["docs/a.txt"]
    item = data["docs/a.txt"]
    assert item["sha256"] == hashlib.sha256(b"abc").hexdigest()
    assert item["size"] == 3 and item["mtime"].endswith("+00:00")


def test_unchanged(tmp_path, capsys):
    setup_folder(tmp_path)
    main(["baseline"], tmp_path)
    assert main(["check"], tmp_path) == 0
    assert "No changes detected" in capsys.readouterr().out


def test_added(tmp_path):
    folder = setup_folder(tmp_path)
    old = snapshot(folder)
    (folder / "a.txt").touch()
    assert compare(old, snapshot(folder))["Added"] == ["a.txt"]


def test_same_size_edit(tmp_path):
    folder = setup_folder(tmp_path)
    old = snapshot(folder)
    (folder / "docs/a.txt").write_bytes(b"abd")
    assert compare(old, snapshot(folder))["Modified"] == ["docs/a.txt"]


def test_deleted(tmp_path):
    folder = setup_folder(tmp_path)
    old = snapshot(folder)
    (folder / "docs/a.txt").unlink()
    assert compare(old, snapshot(folder))["Deleted"] == ["docs/a.txt"]


def test_mixed_report(tmp_path, capsys):
    folder = setup_folder(tmp_path)
    (folder / "remove.txt").touch()
    main(["baseline"], tmp_path)
    (folder / "remove.txt").unlink()
    (folder / "new.txt").touch()
    (folder / "docs/a.txt").write_bytes(b"abcd")
    assert main(["check"], tmp_path) == 1
    output = capsys.readouterr().out
    assert "Added (1)\n  new.txt" in output
    assert "Modified (1)\n  docs/a.txt" in output
    assert "Deleted (1)\n  remove.txt" in output
    assert "3 bytes" in output and "4 bytes" in output


def test_timestamp_only(tmp_path):
    folder = setup_folder(tmp_path)
    old = snapshot(folder)
    os.utime(folder / "docs/a.txt", (1000000000, 1000000000))
    assert not any(compare(old, snapshot(folder)).values())


def test_missing_or_broken_baseline(tmp_path):
    setup_folder(tmp_path)
    assert main(["check"], tmp_path) == 2
    (tmp_path / "baseline.json").write_text("{")
    assert main(["check"], tmp_path) == 2


def test_protected_baseline(tmp_path):
    folder = setup_folder(tmp_path)
    main(["baseline"], tmp_path)
    (folder / "new.txt").touch()
    assert main(["baseline"], tmp_path) == 2
    assert main(["check"], tmp_path) == 1


def test_incomplete_scan(tmp_path):
    setup_folder(tmp_path)
    with patch(snapshot.__module__ + ".hash_file", side_effect=PermissionError("Denied")):
        assert main(["baseline"], tmp_path) == 2
    assert not (tmp_path / "baseline.json").exists()


def test_moved_project(tmp_path):
    setup_folder(tmp_path)
    main(["baseline"], tmp_path)
    moved = tmp_path / "moved"
    moved.mkdir()
    for name in ["baseline.json", "test_folder"]:
        (tmp_path / name).rename(moved / name)
    assert main(["check"], moved) == 0
