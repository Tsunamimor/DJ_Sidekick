"""Checksum manifest for the music library and test library (PRD guard D4).

Fingerprints every file under a library folder and later proves nothing changed.

    python shared/checksum_check.py baseline --library test
    python shared/checksum_check.py check --library test

SAFETY: music files are only ever opened with mode "rb" (read-only). The only
things this script writes are its own SQLite file and report under data/checksums/.

- baseline: records relative path, size, modified time and BLAKE2b hash of every
  file. Progress is saved as it goes, so a stopped run (Ctrl+C) resumes where it
  left off when run again. A finished baseline is never overwritten unless
  --force is given (only when Paddy asks, e.g. after retagging in Picard).
- check: re-hashes every file and compares with the baseline. Reports changed,
  missing and new files. Exit code 0 = nothing changed, 1 = something changed
  (STOP WORK), 2 = could not run (e.g. no baseline).

Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import os
import sqlite3
import sys
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = REPO_ROOT / "config" / "local.toml"
CHECKSUM_DIR = REPO_ROOT / "data" / "checksums"

CHUNK_SIZE = 1024 * 1024  # read files 1 MB at a time
COMMIT_EVERY_SECONDS = 5.0
PROGRESS_EVERY_FILES = 250
MAX_LISTED = 50  # differences printed on screen; the report file lists all

EXIT_OK = 0
EXIT_CHANGED = 1
EXIT_ERROR = 2


class ChecksumError(Exception):
    """A problem that stops the script from running (not a file change)."""


# ---------------------------------------------------------------- config

def load_library_root(library: str, config_path: Path = DEFAULT_CONFIG) -> Path:
    """Look up a library folder (e.g. 'test' or 'music') in config/local.toml."""
    if not config_path.exists():
        raise ChecksumError(
            f"Config file not found: {config_path}\n"
            "Copy config/local.example.toml to config/local.toml and fill in the paths."
        )
    with open(config_path, "rb") as fh:  # read-only
        config = tomllib.load(fh)
    root = config.get("libraries", {}).get(library, "")
    if not root:
        raise ChecksumError(
            f"No path set for library '{library}' in {config_path} ([libraries] section)."
        )
    return Path(root)


# ---------------------------------------------------------------- hashing

def hash_file(path: Path) -> str:
    """BLAKE2b hash of a file's full contents. Opens the file read-only."""
    digest = hashlib.blake2b(digest_size=32)
    with open(path, "rb") as fh:  # read-only, never change this mode
        while chunk := fh.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def iter_files(root: Path):
    """Yield (relative_path, absolute_path) for every file under root, sorted."""
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames):
            abs_path = Path(dirpath) / name
            rel = abs_path.relative_to(root).as_posix()
            yield rel, abs_path


def fingerprint(abs_path: Path) -> tuple[int | None, int | None, str | None, str | None]:
    """Return (size, mtime_ns, hash, error). error is set if the file could not be read."""
    try:
        st = abs_path.stat()
        return st.st_size, st.st_mtime_ns, hash_file(abs_path), None
    except OSError as exc:
        return None, None, None, f"{type(exc).__name__}: {exc}"


# ---------------------------------------------------------------- database

def db_path_for(library: str) -> Path:
    return CHECKSUM_DIR / f"{library}.sqlite"


def open_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS files (
            relpath  TEXT PRIMARY KEY,
            size     INTEGER,
            mtime_ns INTEGER,
            blake2b  TEXT,
            error    TEXT
        );
        """
    )
    return conn


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))


def now() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- baseline

def baseline(root: Path, db_path: Path, force: bool = False, out=sys.stdout) -> int:
    """Create (or resume) the baseline manifest for root. Returns an exit code."""
    if not root.is_dir():
        raise ChecksumError(f"Library folder not found: {root}")

    conn = open_db(db_path)
    try:
        status = get_meta(conn, "status")
        stored_root = get_meta(conn, "root")

        if status == "complete" and not force:
            raise ChecksumError(
                f"A finished baseline already exists ({db_path}).\n"
                "It is never replaced automatically. Use --force only if Paddy asks."
            )
        if stored_root is not None and stored_root != str(root) and not force:
            raise ChecksumError(
                f"Baseline in {db_path} is for a different folder ({stored_root}). "
                "Use --force to start again."
            )
        if force:
            conn.execute("DELETE FROM files")
            conn.execute("DELETE FROM meta")
            conn.commit()

        if get_meta(conn, "status") is None:
            set_meta(conn, "root", str(root))
            set_meta(conn, "status", "in_progress")
            set_meta(conn, "started", now())
            conn.commit()
            print(f"Starting baseline of {root}", file=out)
        else:
            print(f"Resuming baseline of {root}", file=out)

        done = {r[0] for r in conn.execute("SELECT relpath FROM files")}
        print(f"Counting files...", file=out)
        all_files = list(iter_files(root))
        total = len(all_files)
        todo = [(rel, p) for rel, p in all_files if rel not in done]
        print(f"{total} files, {len(done)} already done, {len(todo)} to hash.", file=out)

        last_commit = time.monotonic()
        hashed = 0
        errors = 0
        try:
            for rel, abs_path in todo:
                size, mtime_ns, digest, error = fingerprint(abs_path)
                if error:
                    errors += 1
                    print(f"  could not read (logged, skipped): {rel} – {error}", file=out)
                conn.execute(
                    "INSERT OR REPLACE INTO files VALUES (?, ?, ?, ?, ?)",
                    (rel, size, mtime_ns, digest, error),
                )
                hashed += 1
                if time.monotonic() - last_commit > COMMIT_EVERY_SECONDS:
                    conn.commit()
                    last_commit = time.monotonic()
                if hashed % PROGRESS_EVERY_FILES == 0:
                    print(f"  {len(done) + hashed}/{total} files", file=out)
        except KeyboardInterrupt:
            conn.commit()
            print(
                f"\nStopped after {len(done) + hashed}/{total} files. "
                "Progress is saved; run the same command again to resume.",
                file=out,
            )
            return EXIT_ERROR

        set_meta(conn, "status", "complete")
        set_meta(conn, "finished", now())
        conn.commit()
        print(
            f"Baseline complete: {total} files recorded in {db_path}"
            + (f" ({errors} unreadable, logged)" if errors else ""),
            file=out,
        )
        return EXIT_OK
    finally:
        conn.close()


# ---------------------------------------------------------------- check

@dataclass
class CheckResult:
    total: int = 0
    changed: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    new: list[str] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not (self.changed or self.missing or self.new)


def compare(root: Path, db_path: Path, out=sys.stdout) -> CheckResult:
    """Re-hash every file under root and compare with the stored baseline."""
    if not db_path.exists():
        raise ChecksumError(f"No baseline found ({db_path}). Run 'baseline' first.")
    if not root.is_dir():
        raise ChecksumError(f"Library folder not found: {root}")

    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        if get_meta(conn, "status") != "complete":
            raise ChecksumError(
                "The baseline is not finished yet. Run 'baseline' again to resume it."
            )
        stored_root = get_meta(conn, "root")
        if stored_root != str(root):
            raise ChecksumError(
                f"Baseline is for {stored_root}, but the configured folder is {root}."
            )
        stored = {
            row[0]: row[1:]
            for row in conn.execute("SELECT relpath, size, mtime_ns, blake2b, error FROM files")
        }
    finally:
        conn.close()

    result = CheckResult()
    seen = set()
    current = list(iter_files(root))
    print(f"Checking {len(current)} files against baseline of {len(stored)}...", file=out)
    for i, (rel, abs_path) in enumerate(current, 1):
        seen.add(rel)
        result.total += 1
        if rel not in stored:
            result.new.append(rel)
            continue
        size, mtime_ns, digest, error = fingerprint(abs_path)
        old_size, old_mtime, old_digest, old_error = stored[rel]
        if error or old_error:
            # Unreadable before and still unreadable counts as unchanged.
            if bool(error) != bool(old_error):
                result.changed.append(f"{rel} (readability changed)")
            continue
        if digest != old_digest or size != old_size:
            result.changed.append(f"{rel} (contents changed)")
        elif mtime_ns != old_mtime:
            result.changed.append(f"{rel} (date changed, contents same)")
        if i % PROGRESS_EVERY_FILES == 0:
            print(f"  {i}/{len(current)} files", file=out)

    result.missing = sorted(set(stored) - seen)
    return result


def write_report(library: str, result: CheckResult) -> Path:
    CHECKSUM_DIR.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    report = CHECKSUM_DIR / f"{library}_check_{stamp}.txt"
    lines = [f"Checksum check of '{library}' at {now()}", f"Files checked: {result.total}", ""]
    for title, items in (("CHANGED", result.changed), ("MISSING", result.missing), ("NEW", result.new)):
        lines.append(f"{title} ({len(items)})")
        lines.extend(f"  {x}" for x in items)
        lines.append("")
    report.write_text("\n".join(lines), encoding="utf-8")  # project data, not music
    return report


def print_result(result: CheckResult, out=sys.stdout) -> None:
    if result.clean:
        print(f"OK: all {result.total} files unchanged.", file=out)
        return
    print("\n" + "!" * 60, file=out)
    print("STOP WORK: the library has changed since the baseline.", file=out)
    print("!" * 60, file=out)
    for title, items in (("Changed", result.changed), ("Missing", result.missing), ("New", result.new)):
        if items:
            print(f"\n{title}: {len(items)}", file=out)
            for x in items[:MAX_LISTED]:
                print(f"  {x}", file=out)
            if len(items) > MAX_LISTED:
                print(f"  ... and {len(items) - MAX_LISTED} more (see report file)", file=out)


def check(library: str, root: Path, db_path: Path, out=sys.stdout) -> int:
    result = compare(root, db_path, out=out)
    print_result(result, out=out)
    if not result.clean:
        report = write_report(library, result)
        print(f"\nFull report: {report}", file=out)
        return EXIT_CHANGED
    return EXIT_OK


# ---------------------------------------------------------------- command line

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Checksum manifest for music libraries (read-only).")
    parser.add_argument("command", choices=["baseline", "check"])
    parser.add_argument("--library", required=True, help="Library name from config/local.toml, e.g. test or music")
    parser.add_argument("--force", action="store_true", help="baseline only: replace a finished baseline (Paddy's say-so only)")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    try:
        root = load_library_root(args.library, args.config)
        db_path = db_path_for(args.library)
        if args.command == "baseline":
            return baseline(root, db_path, force=args.force)
        return check(args.library, root, db_path)
    except ChecksumError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
