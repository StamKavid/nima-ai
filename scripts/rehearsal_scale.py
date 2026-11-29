"""Persist a release-sized synthetic cohort and measure a bounded SQL workload."""

import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Barrier
from time import perf_counter
from typing import Any
from uuid import uuid4

import psycopg
from psycopg.conninfo import make_conninfo

from nima.analytics.snapshot import connected
from nima.dataops.access_grants import render_grants
from nima.ingestion.archive import Archive
from nima.ingestion.config import Limits, Query, Summary
from nima.storage.connection import Connection
from nima.storage.postgres import migrate
from nima.storage.runs import RunStore

RECORDS = 100_000
PAGE_SIZE = 100
BUYERS = tuple(str(123 + i) for i in range(10))
SUPPLIER_COUNT = 120
CONCURRENCY = 10
WAVES = 3
SUMMARY_SQL = """
    SELECT (v.normalized -> 'suppliers' -> 0 ->> 'tax_id') COLLATE "C" AS supplier,
           count(*) AS publications
    FROM nima.observations o
    JOIN nima.record_versions v USING (source_id, normalizer_version, content_sha256)
    WHERE o.run_id = %s AND v.normalized -> 'buyer' ->> 'source_key' = %s
    GROUP BY supplier
    ORDER BY publications DESC, supplier
    LIMIT 100
"""


def page_body(number: int) -> bytes:
    buyer = BUYERS[number % len(BUYERS)]
    first_for_buyer = number // len(BUYERS) * PAGE_SIZE
    rows = [
        {
            "referenceNumber": f"SYNTHETIC-SCALE-{number * PAGE_SIZE + i:07d}",
            "title": "Synthetic scale rehearsal",
            "cancelled": False,
            "organization": {"key": buyer, "value": "Synthetic buyer"},
            "contractingDataDetails": {
                "contractingMembersDataList": [
                    {
                        "name": "Synthetic supplier",
                        "vatNumber": f"{(first_for_buyer + i) % SUPPLIER_COUNT + 1:09d}",
                        "country": {"key": "EL"},
                    }
                ]
            },
        }
        for i in range(PAGE_SIZE)
    ]
    pages = RECORDS // PAGE_SIZE
    return json.dumps(
        {
            "number": number,
            "size": PAGE_SIZE,
            "totalElements": RECORDS,
            "totalPages": pages,
            "last": number == pages - 1,
            "content": rows,
        },
        separators=(",", ":"),
    ).encode()


def expected_rows() -> list[tuple[str, int]]:
    base, remainder = divmod(RECORDS // len(BUYERS), SUPPLIER_COUNT)
    return [(f"{i:09d}", base + int(i <= remainder)) for i in range(1, 101)]


def measure_scale(admin: str, output: Path, observed: datetime) -> dict[str, object]:
    database = "nima_rehearsal_scale"
    role = "nima_scale_reader"
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute("CREATE DATABASE nima_rehearsal_scale")
        connection.execute("CREATE ROLE nima_scale_reader LOGIN")
    dsn = make_conninfo(admin, dbname=database)
    migrate(dsn)
    run = uuid4()
    store = RunStore(dsn, Archive(output / "scale-archive"), run, Limits(max_pages=1000))
    day = observed.date()
    start = perf_counter()
    with store.lease():
        store.begin(Query(day, day, BUYERS))
        for number in range(RECORDS // PAGE_SIZE):
            store.commit_page(run, page_body(number), observed_at=observed, owner=store.owner)
            if (number + 1) % 250 == 0:
                print(f"Archived and persisted {(number + 1) * PAGE_SIZE:,} records.", flush=True)
        store.finish(
            Summary(
                status="complete",
                collection_complete=True,
                normalization_complete=True,
                pages=1000,
                records=RECORDS,
                normalized=RECORDS,
                expected_records=RECORDS,
                expected_pages=1000,
            )
        )
    ingestion_seconds = perf_counter() - start
    with psycopg.connect(dsn, autocommit=True) as connection:
        counts = connection.execute(
            """SELECT (SELECT count(*) FROM nima.observations),
               (SELECT count(*) FROM nima.record_versions),
               (SELECT count(*) FROM nima.quarantine),
               (SELECT count(*) FROM nima.raw_objects),
               pg_database_size(current_database())"""
        ).fetchone()
        if counts is None or tuple(counts[:4]) != (RECORDS, RECORDS, 0, 1000):
            raise RuntimeError("Persisted workload counts do not match the fixture.")
        connection.execute("ANALYZE")
        connection.execute(render_grants("analytics-reader", role))
        indexes = connection.execute(
            """SELECT indexname FROM pg_indexes
               WHERE schemaname='nima' AND tablename IN ('observations','record_versions')
               ORDER BY 1"""
        ).fetchall()

    reader = make_conninfo(dsn, user=role)
    expected = expected_rows()

    def query(connection: Connection, buyer: str) -> list[tuple[Any, ...]]:
        return connection.execute(SUMMARY_SQL, (run, buyer)).fetchall()

    if connected(reader, lambda c: query(c, BUYERS[0])) != expected:
        raise RuntimeError("Top-100 query disagrees with the synthetic known answer.")

    samples: list[float] = []
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        for _ in range(WAVES):
            barrier = Barrier(CONCURRENCY, timeout=20)

            def read(buyer: str, gate: Barrier) -> float:
                gate.wait()
                before = perf_counter()
                actual = connected(reader, lambda c: query(c, buyer))
                elapsed = perf_counter() - before
                if actual != expected:
                    raise RuntimeError("Concurrent summary disagrees with the known answer.")
                return elapsed

            futures = [pool.submit(read, buyer, barrier) for buyer in BUYERS]
            samples.extend(f.result(timeout=45) for f in futures)

    def explain(connection: Connection) -> object:
        row = connection.execute(
            "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + SUMMARY_SQL, (run, BUYERS[0])
        ).fetchone()
        if row is None:
            raise RuntimeError("EXPLAIN returned no plan.")
        return row[0]

    plan = connected(reader, explain)
    (output / "query-plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    p95 = sorted(samples)[math.ceil(len(samples) * 0.95) - 1]
    return {
        "persisted_observations": counts[0],
        "persisted_versions": counts[1],
        "quarantined": counts[2],
        "archived_pages": counts[3],
        "database_bytes_before_analyze": counts[4],
        "archive_and_persist_seconds": round(ingestion_seconds, 3),
        "fixture_buyers": len(BUYERS),
        "publications_per_buyer": RECORDS // len(BUYERS),
        "supplier_groups_per_buyer": SUPPLIER_COUNT,
        "top_supplier_participations": expected[0][1],
        "reads": len(samples),
        "rows_per_read": len(expected),
        "concurrency": CONCURRENCY,
        "p95_seconds": round(p95, 3),
        "under_two_seconds": p95 < 2,
        "indexes": [row[0] for row in indexes],
    }
