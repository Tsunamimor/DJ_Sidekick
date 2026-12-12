"""Write-guard test (PRD guard D2): proves the read-only Windows account works.

PADDY RUNS THIS HIMSELF, logged in as the read-only account (djbrain),
against ONE file in the test library:

    python shared/write_guard_test.py "D:\\Paddy\\DJ_Sidekick_TestLibrary\\Some Artist\\track.mp3"

This is the one deliberate exception to CLAUDE.md Rule 1. It tries two things
and expects Windows to REFUSE both:

  1. Open the named file for read+write ("r+b") and close it straight away.
     Nothing is ever written: no write() call exists in this script.
  2. Create a new empty file in the same folder.

PASS = both refused with "permission denied".
FAIL = either was allowed. Still nothing is written to the music file; if the
empty file in step 2 was created, it is removed again at once. The checksum
check then runs to prove the music file is unchanged.

It refuses to run on anything outside the test library from config/local.toml.
"""

from __future__ import annotations

import argparse
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checksum_check as cc  # noqa: E402


def try_open_for_write(target: Path) -> bool:
    """Return True if Windows ALLOWED opening the file for writing (bad)."""
    try:
        fh = open(target, "r+b")  # deliberate write-mode open; nothing is written
    except PermissionError:
        return False
    fh.close()  # closed immediately, untouched
    return True


def try_create_file(folder: Path) -> bool:
    """Return True if Windows ALLOWED creating a new file in the folder (bad)."""
    probe = folder / f"_write_guard_probe_{uuid.uuid4().hex}.tmp"
    try:
        fd = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except PermissionError:
        return False
    os.close(fd)
    os.remove(probe)  # our own empty probe file, never a music file
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prove the read-only account cannot write to the test library.")
    parser.add_argument("file", type=Path, help="One existing file inside the test library")
    parser.add_argument("--yes", action="store_true", help="Skip the confirmation prompt")
    args = parser.parse_args(argv)

    test_root = cc.load_library_root("test").resolve()
    target = args.file.resolve()
    if not target.is_file():
        print(f"ERROR: not an existing file: {target}")
        return cc.EXIT_ERROR
    if test_root not in target.parents:
        print(f"ERROR: {target} is not inside the test library ({test_root}). Refusing.")
        return cc.EXIT_ERROR

    print(f"Running as Windows user: {os.environ.get('USERNAME', '?')}")
    print(f"Target file: {target}")
    if not args.yes:
        answer = input("This tries (and should fail) to open the file for writing. Type YES to continue: ")
        if answer.strip() != "YES":
            print("Cancelled.")
            return cc.EXIT_ERROR

    open_allowed = try_open_for_write(target)
    create_allowed = try_create_file(target.parent)

    print(f"1. Open file for writing:   {'ALLOWED  <-- FAIL' if open_allowed else 'refused (good)'}")
    print(f"2. Create file in folder:   {'ALLOWED  <-- FAIL' if create_allowed else 'refused (good)'}")

    print("\nRunning the checksum check on the test library...")
    try:
        check_code = cc.check("test", test_root, cc.db_path_for("test"))
    except cc.ChecksumError as exc:
        print(f"Checksum check could not run: {exc}")
        check_code = cc.EXIT_ERROR

    if open_allowed or create_allowed:
        print("\nWRITE GUARD FAIL: the account can write to the test library. Fix the folder permissions (see docs/05_Week0_Checklist.md).")
        return 1
    if check_code != cc.EXIT_OK:
        print("\nWrite attempts were refused, but the checksum check did not pass. Stop and investigate.")
        return 1
    print("\nWRITE GUARD PASS: write attempts refused and checksums unchanged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
