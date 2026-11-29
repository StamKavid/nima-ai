"""Run an offline Nima rehearsal in a private PostgreSQL 17 scratch cluster."""

import argparse
import hashlib
import json
import math
import os
import platform
import shlex
import shutil
import subprocess  # nosec B404
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from tempfile import gettempdir, mkdtemp
from threading import Barrier
from time import perf_counter
from uuid import uuid4

import psycopg
from psycopg.conninfo import make_conninfo

from nima.analytics.buyer_readout import prepare_buyer_result
from nima.analytics.buyer_request import BuyerRequest
from nima.dataops.access_grants import render_grants
from nima.graph.pilot_archive import ArchiveBinding
from nima.ingestion.archive import Archive
from nima.ingestion.config import Limits, Query, Summary
from nima.projections.worker import drain
from nima.sources.kimdis import KimdisAdapter
from nima.storage.postgres import migrate
from nima.storage.runs import RunStore
from scripts.rehearsal_scale import measure_scale

SIZE = 100
PAGES = 1000
CONCURRENCY = 10
WAVES = 3
OBSERVED = datetime(2026, 1, 1, tzinfo=UTC)


def fixture_page(number: int, pages: int) -> bytes:
    rows = [
        {
            "referenceNumber": f"SYNTHETIC-{number * SIZE + i:07d}",
            "title": "Synthetic local rehearsal",
            "cancelled": False,
            "organization": {"key": "123", "value": "Synthetic buyer"},
            "contractingDataDetails": {
                "contractingMembersDataList": [
                    {
                        "name": "Synthetic supplier",
                        "vatNumber": f"{(1 if i < 60 else i):09d}",
                        "country": {"key": "EL"},
                    }
                ]
            },
        }
        for i in range(SIZE)
    ]
    return json.dumps(
        {
            "content": rows,
            "number": number,
            "size": SIZE,
            "totalElements": SIZE * pages,
            "totalPages": pages,
            "last": number == pages - 1,
        },
        separators=(",", ":"),
    ).encode()


def measure_normalization() -> dict[str, int | float | str]:
    adapter = KimdisAdapter()
    seconds = 0.0
    digest = hashlib.sha256()
    for number in range(PAGES):
        raw = fixture_page(number, PAGES)
        digest.update(raw)
        start = perf_counter()
        page = adapter.normalize_page(raw)
        seconds += perf_counter() - start
        if len(page.records) != SIZE or page.issues:
            raise RuntimeError("Synthetic page failed normalization.")
    return {
        "records": SIZE * PAGES,
        "seconds": round(seconds, 3),
        "fixture_sha256": digest.hexdigest(),
    }


def pg_tools() -> dict[str, str]:
    paths = {}
    for name in ("initdb", "pg_ctl", "pg_dump", "pg_restore"):
        path = shutil.which(name)
        if path is None:
            raise RuntimeError(f"Add PostgreSQL 17's bin directory to PATH. Missing {name}.")
        paths[name] = path
        version = pg_command(path, "--version", capture=True).decode().split()
        if not version[2].startswith("17."):
            raise RuntimeError(f"{name} must be PostgreSQL 17.")
    return paths


def pg_command(executable: str, *args: str, capture: bool = False) -> bytes:
    # All executables are resolved from the local PostgreSQL toolchain.
    return (
        subprocess.run(  # nosec B603
            [executable, *args],
            check=True,
            timeout=90,
            stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        ).stdout
        or b""
    )


def seed(dsn: str, archive_root: Path) -> BuyerRequest:
    migrate(dsn)
    run = uuid4()
    store = RunStore(dsn, Archive(archive_root), run, Limits())
    day = OBSERVED.date()
    with store.lease():
        store.begin(Query(day, day, ("123",)))
        store.commit_page(run, fixture_page(0, 1), observed_at=OBSERVED, owner=store.owner)
        store.finish(Summary(status="complete"))
    drain(dsn, run_id=run)
    return BuyerRequest((run,), OBSERVED, "123", (ArchiveBinding("kimdis", run, archive_root),))


def check_reads(dsn: str, request: BuyerRequest, expected: bytes) -> dict[str, int | float]:
    samples: list[float] = []
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        for _ in range(WAVES):
            barrier = Barrier(CONCURRENCY, timeout=15)

            def read(gate: Barrier) -> float:
                gate.wait()
                start = perf_counter()
                actual = prepare_buyer_result(dsn, request).body
                seconds = perf_counter() - start
                if actual != expected:
                    raise RuntimeError("Concurrent readout differs from the reference.")
                return seconds

            samples.extend(
                f.result(timeout=30)
                for f in [pool.submit(read, barrier) for _ in range(CONCURRENCY)]
            )
    p95 = sorted(samples)[math.ceil(len(samples) * 0.95) - 1]
    return {"reads": len(samples), "concurrency": CONCURRENCY, "p95_seconds": round(p95, 3)}


def measure_database(tools: dict[str, str], socket: Path, output: Path) -> dict[str, object]:
    admin = make_conninfo("", host=str(socket), port=5432, user="postgres", dbname="postgres")
    source = make_conninfo(admin, dbname="nima_rehearsal_source")
    target = make_conninfo(admin, dbname="nima_rehearsal_restore")
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute("CREATE DATABASE nima_rehearsal_source")
        connection.execute("CREATE DATABASE nima_rehearsal_restore")
        connection.execute("CREATE ROLE nima_rehearsal_reader LOGIN")
    request = seed(source, output / "archive")
    with psycopg.connect(source, autocommit=True) as connection:
        connection.execute(render_grants("analytics-reader", "nima_rehearsal_reader"))
    reader = make_conninfo(source, user="nima_rehearsal_reader")
    before = prepare_buyer_result(reader, request)
    if (
        before.metric.buyer_records,
        before.metric.resolved_records,
        before.metric.top_record_count,
    ) != (
        100,
        100,
        60,
    ):
        raise RuntimeError("Synthetic fixture differs from the known answer.")
    concurrency = check_reads(reader, request, before.body)
    dump = output / "rehearsal.dump"
    pg_command(
        tools["pg_dump"],
        "--dbname",
        source,
        "--format=custom",
        "--no-owner",
        "--no-privileges",
        "--file",
        str(dump),
    )
    start = perf_counter()
    pg_command(
        tools["pg_restore"],
        "--dbname",
        target,
        "--no-owner",
        "--no-privileges",
        "--exit-on-error",
        "--single-transaction",
        str(dump),
    )
    restored_root = output / "restored-archive"
    shutil.copytree(output / "archive", restored_root)
    with psycopg.connect(target, autocommit=True) as connection:
        connection.execute(render_grants("analytics-reader", "nima_rehearsal_reader"))
    restored_reader = make_conninfo(target, user="nima_rehearsal_reader")
    restored_request = replace(
        request, archive_bindings=(replace(request.archive_bindings[0], root=restored_root),)
    )
    if prepare_buyer_result(restored_reader, restored_request).body != before.body:
        raise RuntimeError("Restore report differs from the original.")
    restore_seconds = perf_counter() - start
    (output / "buyer-report.json").write_bytes(before.body)
    return {
        "fixture_records": SIZE,
        "top_supplier_participations": before.metric.top_record_count,
        "concurrent_readout": concurrency,
        "restore_and_verification_seconds": round(restore_seconds, 3),
        "restore_byte_identical": True,
        "dump_sha256": hashlib.sha256(dump.read_bytes()).hexdigest(),
        "report_sha256": hashlib.sha256(before.body).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--scale", action="store_true", help="Persist and query 100,000 records.")
    args = parser.parse_args()
    if os.name != "posix" or os.geteuid() == 0:
        parser.error("Run as a regular user on Linux, macOS or WSL.")
    for variable in tuple(os.environ):
        if variable.startswith("PG"):
            os.environ.pop(variable)
    tools = pg_tools()
    output = args.output_dir.expanduser().resolve()
    markers = (parent / ".git" for parent in (output, *output.parents))
    if ".git" in output.parts or any(
        marker.is_file() or (marker / "HEAD").is_file() for marker in markers
    ):
        parser.error("Choose an output directory outside Git.")
    if (
        args.scale
        and min(shutil.disk_usage(output.parent).free, shutil.disk_usage(gettempdir()).free)
        < 384 * 1024 * 1024
    ):
        parser.error(
            "The scale run needs at least 384 MiB free for its scratch database and archives."
        )
    os.umask(0o077)
    output.mkdir(mode=0o700)
    normalized = None if args.scale else measure_normalization()
    root = Path(mkdtemp(prefix="nima-pg-"))
    data = root / "data"
    try:
        socket = root / "socket"
        socket.mkdir(mode=0o700)
        pg_command(
            tools["initdb"],
            "-D",
            str(data),
            "-U",
            "postgres",
            "--auth=trust",
            "--no-locale",
            "--encoding=UTF8",
        )
        options = shlex.join(
            [
                "-c",
                "listen_addresses=",
                "-k",
                str(socket),
                "-c",
                "unix_socket_permissions=0700",
                "-c",
                "max_wal_size=96MB",
                "-c",
                "min_wal_size=32MB",
            ]
        )
        pg_command(
            tools["pg_ctl"],
            "-D",
            str(data),
            "-l",
            str(output / "postgres.log"),
            "-o",
            options,
            "-w",
            "start",
        )
        if args.scale:
            admin = make_conninfo(
                "", host=str(socket), port=5432, user="postgres", dbname="postgres"
            )
            database = measure_scale(admin, output, OBSERVED)
        else:
            database = measure_database(tools, socket, output)
    finally:
        if (data / "postmaster.pid").exists():
            # Preserve the scratch directory if stopping PostgreSQL fails.
            pg_command(tools["pg_ctl"], "-D", str(data), "-m", "fast", "-w", "stop")
        shutil.rmtree(root)
    result = {
        "platform": platform.system(),
        "logical_cpus": os.cpu_count(),
        **(
            {"scale": database}
            if args.scale
            else {"normalization": normalized, "database": database}
        ),
        "source_requests": 0,
    }
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
