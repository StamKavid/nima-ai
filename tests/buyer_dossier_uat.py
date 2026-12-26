"""Build two fictional cohorts and start the real local dossier application."""

import argparse
import os
import shutil
from pathlib import Path

import psycopg
from psycopg.conninfo import make_conninfo

from nima.analytics.buyer_readout import prepare_buyer_result
from nima.dataops.access_grants import render_grants
from nima.storage.postgres import migrate
from nima.views.dossier import serve
from nima.views.request import BuyerViewEntry
from tests.buyer_acceptance_samples import request_file
from tests.test_buyer_dossier_api import config_for
from tests.test_buyer_readout import record, request_for
from tests.test_citation_acceptance import subject
from tests.test_cpv_readout import seed


def main(root: Path, port: int) -> int:
    if root.parent != Path("/tmp") or not root.name.startswith("nima-dossier-uat."):
        raise ValueError("Start this rehearsal using scripts/start-buyer-dossier-uat.sh")
    owner = make_conninfo("", host=str(root / "socket"), dbname="postgres", user="nima_uat")
    migrate(owner)
    with psycopg.connect(owner, autocommit=True) as db:
        db.execute("CREATE ROLE nima_uat_reader LOGIN")
        db.execute(render_grants("analytics-reader", "nima_uat_reader"))
    reader = make_conninfo(owner, user="nima_uat_reader")
    baseline = root / "manual-baseline"
    baseline.mkdir(mode=0o700)

    entries = []
    for group, buyer, rows in (
        (
            "Works",
            "B1",
            (
                ("W-A", ["111111111"]),
                ("W-B", ["222222222"]),
                ("W-C", ["111111111", "222222222"]),
            ),
        ),
        (
            "Services",
            "B2",
            (
                ("S-A", ["333333333"]),
                ("S-B", ["444444444"]),
                ("S-C", ["333333333", "444444444"]),
                ("S-D", None),
            ),
        ),
    ):
        directory = root / group
        directory.mkdir(mode=0o700)
        archive = directory / "raw"
        publications = [{**record(ref, buyer, ids), "cancelled": False} for ref, ids in rows]
        request = request_for(seed(owner, archive, publications), archive, buyer=buyer)
        report = prepare_buyer_result(reader, request)
        entries.append(
            BuyerViewEntry(
                f"Fictional {group}",
                request_file(request, directory / "request.json"),
                subject(directory / "report", report.body),
            )
        )
        (original,) = archive.rglob("*.body")
        shutil.copyfile(original, baseline / f"{group.lower()}-original.json")

    config = config_for(root / "view.json", *entries)
    os.environ["NIMA_DATABASE_URL"] = reader
    print(f"Fictional buyer-dossier rehearsal at http://127.0.0.1:{port}/", flush=True)
    print(f"Raw JSON for the manual task is in {baseline}", flush=True)
    # Fictional numbers, and the task opens originals, so use the operator's view.
    return serve(config, port, show_private_data=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("port", type=int)
    args = parser.parse_args()
    raise SystemExit(main(args.root, args.port))
