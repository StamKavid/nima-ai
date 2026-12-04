"""Exercise the operator CLI against an isolated, pinned backup bundle."""

import hashlib
import json
from pathlib import Path

import pytest

from scripts.verify_backup_bundle import main


def manifest(bundle: Path, members: dict[str, bytes]) -> str:
    body = json.dumps(
        {
            name: {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
            for name, value in members.items()
        }
    ).encode()
    path = bundle / "manifest.json"
    path.write_bytes(body)
    path.chmod(0o600)
    return hashlib.sha256(body).hexdigest()


@pytest.fixture
def backup(tmp_path: Path) -> tuple[Path, str]:
    bundle = tmp_path / "received"
    bundle.mkdir(mode=0o700)
    (bundle / "archives").mkdir(mode=0o700)
    members = {"nima.dump": b"sql dump", "archives/original.body": b"evidence"}
    for name, body in members.items():
        path = bundle / name
        path.write_bytes(body)
        path.chmod(0o600)
    return bundle, manifest(bundle, members)


def test_received_bundle_matches_retained_pin(
    backup: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    bundle, pin = backup
    assert main(["--bundle", str(bundle), "--manifest-sha256", pin]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "status": "complete",
        "outcome": "verified_backup_bundle",
        "file_count": 2,
        "verified_bytes": 16,
    }


@pytest.mark.parametrize(
    "fault", ["pin", "missing", "extra", "same_size", "symlink", "linked_dir", "hard_link", "mode"]
)
def test_refuses_untrusted_or_changed_bundle(
    backup: tuple[Path, str], fault: str, capsys: pytest.CaptureFixture[str]
) -> None:
    bundle, pin = backup
    evidence = bundle / "archives" / "original.body"
    match fault:
        case "pin":
            pin = "0" * 64
        case "missing":
            evidence.unlink()
        case "extra":
            (bundle / "extra.txt").write_bytes(b"unexpected")
        case "same_size":
            evidence.write_bytes(b"tampered")
        case "symlink":
            evidence.unlink()
            evidence.symlink_to(bundle / "nima.dump")
        case "linked_dir":
            evidence.parent.rename(bundle.parent / "outside")
            evidence.parent.symlink_to(bundle.parent / "outside", target_is_directory=True)
        case "hard_link":
            (bundle.parent / "outside.body").hardlink_to(evidence)
        case "mode":
            evidence.chmod(0o644)
    assert main(["--bundle", str(bundle), "--manifest-sha256", pin]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "failed"
    assert set(report) == {"status", "failure"}


def test_manifest_cannot_reference_outside_bundle(
    backup: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    bundle, _ = backup
    pin = manifest(bundle, {"nima.dump": b"sql dump", "../outside": b"evidence"})
    assert main(["--bundle", str(bundle), "--manifest-sha256", pin]) == 1
    assert json.loads(capsys.readouterr().out)["failure"] == "backup_manifest"
