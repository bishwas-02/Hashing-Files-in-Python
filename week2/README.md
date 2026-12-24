# FileWatch • Week 2

Bishwas Acharya | SkillMe cybersecurity internship

Week 1 hashed individual files. Week 2 walks the local `test_folder` and its subfolders, then compares SHA-256 hashes against a saved JSON snapshot. Only monitor folders you own or have written permission to use. Unauthorized scanning or attacks may be illegal.

## Quick start

Open a terminal in the repository's `week2` directory. Use Python 3.10 or newer. On Windows, substitute `py` for `python` if needed.

```sh
python demo.py
python -m pip install pytest
python -m pytest -q
```

The demo uses a temporary copy of the supplied samples. It checks the five original files, adds docs/new.txt, changes Version 1 to Version 2 in docs/version.txt and deletes old.txt in that copy. Run it before editing the samples.

## Try your own comparison

1. Run `python filewatch.py baseline` once to save `baseline.json` beside the script.
2. Run `python filewatch.py check` to confirm there are no changes.
3. Add, edit or remove files inside your test folder. Run `python filewatch.py check` again. Each check compares with the original baseline.
4. Only after reviewing the changes, move the old baseline somewhere safe to create a new one.

Each relative path maps to a full SHA-256 hash, size in bytes and UTC modification time. Set differences identify added and deleted paths. A shared path is modified only when its hash changes. The report shortens hashes for readability. Renames appear as a deletion and an addition.

The script skips symbolic links and stops on read errors. It runs on demand. Keep a trusted copy of the baseline separate from the monitored files. Exit codes are 0 for success or no change, 1 for detected changes and 2 for errors.
