"""Check a received backup copy against its independently retained manifest pin."""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Never

from nima.evidence import EvidenceError, artifacts
from nima.evidence.publicity import decode, relative

MANIFEST = "manifest.json"
MANIFEST_LIMIT = 4 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")


class BackupError(ValueError):
    """Fixed reason codes suitable for terminal output."""


def manifest_files(body: bytes) -> dict[str, tuple[int, str]]:
    try:
        value = decode(body, limit=MANIFEST_LIMIT)
        if not isinstance(value, dict) or "nima.dump" not in value:
            raise BackupError("backup_manifest")
        files = {}
        for key, entry in value.items():
            name = relative(key)
            if name == MANIFEST or not isinstance(entry, dict) or set(entry) != {"bytes", "sha256"}:
                raise BackupError("backup_manifest")
            size, digest = entry["bytes"], entry["sha256"]
            if type(size) is not int or size < 0 or (name == "nima.dump" and size == 0):
                raise BackupError("backup_manifest")
            if not isinstance(digest, str) or SHA256.fullmatch(digest) is None:
                raise BackupError("backup_manifest")
            files[name] = (size, digest)
        return files
    except EvidenceError:
        raise BackupError("backup_manifest") from None


def fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def verify_file(parent: int, name: str, expected: tuple[int, str]) -> None:
    size, digest = expected
    descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        artifacts.check_private(before, 0o600)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size != size:
            raise BackupError("backup_file")
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
        after = os.fstat(stream.fileno())
        entry = os.stat(name, dir_fd=parent, follow_symlinks=False)
        identity = fingerprint(before)
        if actual != digest or identity != fingerprint(after) or identity != fingerprint(entry):
            raise BackupError("backup_file")


def walk_error(error: OSError) -> Never:
    raise error


def verify_bundle(bundle: Path, expected_manifest_sha256: str) -> dict[str, str | int]:
    if not bundle.is_absolute() or SHA256.fullmatch(expected_manifest_sha256) is None:
        raise BackupError("backup_configuration")
    root = artifacts.directory(bundle, private=True)
    try:
        body = artifacts.read(root, MANIFEST, limit=MANIFEST_LIMIT, private=True)
        if hashlib.sha256(body).hexdigest() != expected_manifest_sha256:
            raise BackupError("backup_pin")
        files = manifest_files(body)
        count = len(files)
        total_bytes = sum(size for size, _ in files.values())
        files[MANIFEST] = (len(body), expected_manifest_sha256)
        for path, directories, names, descriptor in os.fwalk(".", dir_fd=root, onerror=walk_error):
            for name in directories:
                info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                artifacts.check_private(info, 0o700)
                if not stat.S_ISDIR(info.st_mode):
                    raise BackupError("backup_inventory")
            for name in names:
                member = (Path(path) / name).as_posix()
                expected = files.pop(member, None)
                if expected is None:
                    raise BackupError("backup_inventory")
                verify_file(descriptor, name, expected)
        if files:
            raise BackupError("backup_inventory")
        return {
            "status": "complete",
            "outcome": "verified_backup_bundle",
            "file_count": count,
            "verified_bytes": total_bytes,
        }
    finally:
        os.close(root)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True, help="Pin retained outside the copy")
    args = parser.parse_args(argv)
    try:
        result = verify_bundle(args.bundle, args.manifest_sha256)
    except BackupError as error:
        print(json.dumps({"status": "failed", "failure": str(error)}))
        return 2 if str(error) == "backup_configuration" else 1
    except (OSError, EvidenceError, RecursionError):
        print(json.dumps({"status": "failed", "failure": "backup_path"}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
