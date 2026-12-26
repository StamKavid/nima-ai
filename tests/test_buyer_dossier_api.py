"""Exercise the local dossier against actual SQL, retained bytes and a read-only role."""

import asyncio
import hashlib
import json
from pathlib import Path

import httpx
import pytest

from nima.views.dossier import create_app, serve
from nima.views.request import BuyerViewEntry, ViewError
from tests.test_analytics_snapshot import reader, state
from tests.test_buyer_view_native import selection


def config_for(path: Path, *entries: BuyerViewEntry) -> Path:
    path.write_text(
        json.dumps(
            {
                "version": "nima-buyer-evidence-view-request-v1",
                "entries": [
                    {
                        "label": entry.label,
                        "request_path": str(entry.request_path),
                        "report_path": str(entry.report_path),
                    }
                    for entry in entries
                ],
            }
        ),
        encoding="utf-8",
    )
    path.chmod(0o600)
    return path


def test_dossier_matches_verified_readout_and_downloads_only_known_originals(
    pg_dsn: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def external_http(*args: object, **kwargs: object) -> None:
        pytest.fail("A dossier attempted outbound HTTP")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", external_http)
    entry = selection(pg_dsn, tmp_path / "cohort")
    config = config_for(tmp_path / "view.json", entry)
    before = state(pg_dsn)
    with reader(pg_dsn) as (dsn, _):
        app = create_app(dsn, config, show_private_data=True)

    async def verify() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
            page = await client.get("/")
            assert page.status_code == 200 and '<main class="shell">' in page.text
            policy = page.headers["content-security-policy"]
            assert "frame-ancestors 'none'" in policy
            assert "font-src 'self'" in policy
            assert "no-store" in page.headers["cache-control"]
            css = await client.get("/assets/dossier.css")
            script = await client.get("/assets/dossier.js")
            assert css.headers["content-type"].startswith("text/css")
            assert script.headers["content-type"].startswith("text/javascript")
            font = await client.get("/assets/geologica.ttf")
            assert font.status_code == 200 and font.headers["content-type"] == "font/ttf"
            assert font.content.startswith(b"\x00\x01\x00\x00")
            assert "no-store" in font.headers["cache-control"]
            assert (await client.get("/assets/view.html")).status_code == 404
            response = await client.get("/v1/buyer-dossier")
            assert response.status_code == 200 and "no-store" in response.headers["cache-control"]
            assert (await client.get("/v1/buyer-dossier")).content == response.content
            assert str(tmp_path).encode() not in response.content
            document = response.json()
            assert document["version"] == "nima-buyer-dossier-v1"
            assert document["readout"] == json.loads(entry.report_path.read_bytes())
            assert (
                document["readout_sha256"]
                == hashlib.sha256(entry.report_path.read_bytes()).hexdigest()
            )
            assert document["assessment"]["assessment"]["status"] == "ready"
            assert document["insight_status"] == "review_required"
            for original in document["originals"]:
                download = await client.get(original["url"])
                assert download.status_code == 200
                assert download.headers["content-type"] == "application/octet-stream"
                assert download.headers["content-disposition"].startswith("attachment;")
                assert hashlib.sha256(download.content).hexdigest() == original["sha256"]
                assert len(download.content) == original["byte_length"]
            assert document["originals"]
            assert (await client.get("/v1/buyer-dossier/originals/" + "a" * 64)).status_code == 404
            assert (await client.get(document["originals"][0]["url"] + "?x=y")).status_code == 400
            assert (await client.get("/v1/buyer-dossier?buyer=other")).status_code == 400
            assert (await client.post("/v1/buyer-dossier")).status_code == 405
            assert (
                await client.get("/v1/buyer-dossier", headers={"Host": "other.example"})
            ).status_code == 400

    asyncio.run(verify())
    assert state(pg_dsn) == before


def test_missing_original_refuses_startup(pg_dsn: str, tmp_path: Path) -> None:
    entry = selection(pg_dsn, tmp_path / "cohort")
    config = config_for(tmp_path / "view.json", entry)
    next((tmp_path / "cohort" / "raw").rglob("*.body")).unlink()
    with reader(pg_dsn) as (dsn, _), pytest.raises(ViewError, match="^view_evidence$"):
        create_app(dsn, config)


def test_dossiers_keep_original_downloads_within_each_saved_cohort(
    pg_dsn: str, tmp_path: Path
) -> None:
    first = selection(pg_dsn, tmp_path / "first")
    second = selection(pg_dsn, tmp_path / "second", unknown=True)
    with reader(pg_dsn) as (dsn, _):
        app = create_app(
            dsn, config_for(tmp_path / "view.json", first, second), show_private_data=True
        )

    async def verify() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
            base = "/v1/buyer-dossiers"
            index = (await client.get(base)).json()
            one, two = index["entries"]
            assert index["version"] == "nima-buyer-dossier-index-v1"
            assert [one["label"], two["label"]] == [first.label, second.label]
            scopes = [f"{base}/{item['id']}" for item in (one, two)]
            asset = []
            for entry, scope in zip((first, second), scopes, strict=True):
                document = (await client.get(scope)).json()
                assert document["readout"] == json.loads(entry.report_path.read_bytes())
                (original,) = document["originals"]
                download = await client.get(original["url"])
                assert original["url"] == scope + "/originals/" + original["sha256"]
                assert hashlib.sha256(download.content).hexdigest() == original["sha256"]
                asset.append(original["sha256"])
            assert asset[0] != asset[1]
            assert (await client.get(scopes[0] + "/originals/" + asset[1])).status_code == 404
            assert (await client.get(scopes[1] + "/originals/" + asset[0])).status_code == 404
            assert (await client.get(base + "/" + "f" * 64)).status_code == 404
            legacy = "/v1/buyer-dossier"
            assert (await client.get(legacy)).json()["label"] == first.label
            assert (await client.get(legacy + "/originals/" + asset[1])).status_code == 404

    asyncio.run(verify())


def test_dossier_refuses_output_overflow(
    pg_dsn: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry = selection(pg_dsn, tmp_path / "cohort")
    with reader(pg_dsn) as (dsn, _):
        config = config_for(tmp_path / "view.json", entry)
        monkeypatch.setattr("nima.views.dossier.MAX_DOSSIER_BYTES", 1)
        with pytest.raises(ViewError, match="^view_limit$"):
            create_app(dsn, config)
        with pytest.raises(ViewError, match="^view_limit$"):
            create_app(dsn, config, show_private_data=True)


def test_cli_refuses_invalid_port_without_opening_a_listener(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert serve(tmp_path / "view.json", 65536) == 2
    assert json.loads(capsys.readouterr().out)["failure"] == "view_input"


def companies_file(
    path: Path, *numbers: object, version: str = "nima-confirmed-companies-v1"
) -> Path:
    path.write_text(json.dumps({"version": version, "tax_numbers": numbers}), encoding="utf-8")
    path.chmod(0o600)
    return path


def tax_numbers(entry: BuyerViewEntry) -> list[str]:
    report = json.loads(entry.report_path.read_bytes())
    return [
        row["supplier_key"].removeprefix("GR:") for row in report["metric"]["result"]["suppliers"]
    ]


@pytest.mark.parametrize("confirm_first", [False, True])
def test_participants_get_only_confirmed_numbers_and_no_originals(
    pg_dsn: str, tmp_path: Path, confirm_first: bool
) -> None:
    entry = selection(pg_dsn, tmp_path / "cohort")
    numbers = tax_numbers(entry)
    assert len(numbers) >= 2
    companies = companies_file(tmp_path / "companies.json", numbers[0]) if confirm_first else None
    with reader(pg_dsn) as (dsn, _):
        app = create_app(dsn, config_for(tmp_path / "view.json", entry), companies=companies)
    private = json.loads(entry.report_path.read_bytes())

    async def verify() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
            index = await client.get("/v1/buyer-dossiers")
            scope = "/v1/buyer-dossiers/" + index.json()["entries"][0]["id"]
            for url in ("/v1/buyer-dossier", scope):
                response = await client.get(url)
                document = response.json()
                for number in numbers[1:] if confirm_first else numbers:
                    assert number not in response.text
                assert document["version"] == "nima-buyer-dossier-shared-v1"
                assert document["originals"] == [] and "reported_suppliers" not in response.text
                shown = document["readout"]["metric"]["result"]["suppliers"]
                first = "GR:" + numbers[0] if confirm_first else "Supplier 1"
                assert [row["supplier_key"] for row in shown[:2]] == [first, "Supplier 2"]
                original = private["metric"]["result"]["suppliers"]
                assert [(r["record_count"], r["source_ids"]) for r in shown] == [
                    (r["record_count"], r["source_ids"]) for r in original
                ]
                for page in private["verified_pages"]:
                    digest = page["raw_sha256"]
                    assert (await client.get(f"{url}/originals/{digest}")).status_code == 404

    asyncio.run(verify())


@pytest.mark.parametrize(
    ("numbers", "version"),
    [
        (["12345678"], "nima-confirmed-companies-v1"),
        (["000000000"], "nima-confirmed-companies-v1"),
        ([123456789], "nima-confirmed-companies-v1"),
        (["123456789"], "other"),
    ],
)
def test_unusable_company_list_refuses_startup(
    tmp_path: Path, numbers: list[object], version: str
) -> None:
    path = companies_file(tmp_path / "companies.json", *numbers, version=version)
    with pytest.raises(ViewError, match="^view_input$"):
        create_app("unused", tmp_path / "view.json", companies=path)


@pytest.mark.parametrize("text", ["{", "[]", '{"version":"nima-confirmed-companies-v1"}'])
def test_malformed_company_list_refuses_startup(tmp_path: Path, text: str) -> None:
    path = companies_file(tmp_path / "companies.json")
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ViewError, match="^view_input$"):
        create_app("unused", tmp_path / "view.json", companies=path)


def test_company_list_cannot_be_combined_with_private_data(tmp_path: Path) -> None:
    with pytest.raises(ViewError, match="^view_input$"):
        create_app(
            "unused",
            tmp_path / "view.json",
            companies=companies_file(tmp_path / "companies.json"),
            show_private_data=True,
        )
