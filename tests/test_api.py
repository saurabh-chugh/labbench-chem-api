from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_list_compounds():
    r = client.get("/compounds")
    assert r.status_code == 200
    assert r.json()["count"] >= 3


def test_unknown_compound_is_404():
    r = client.get("/compounds/VRT-9999")
    assert r.status_code == 404


def test_unknown_barcode_is_404():
    r = client.get("/lookup/barcode/000000")
    assert r.status_code == 404


def test_responses_carry_request_id_and_no_store():
    r = client.get("/health")
    assert r.headers.get("x-request-id")
    assert r.headers.get("cache-control") == "no-store"
