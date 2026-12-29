from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["month"] == "2026-10"


def test_icbs_count_and_order():
    data = client.get("/icbs").json()
    assert len(data) == 36
    assert data[0]["icb_code"] == "QHM"


def test_unknown_icb_returns_404():
    assert client.get("/icbs/XYZ").status_code == 404


def test_tirzepatide_share():
    top = client.get("/medicines/top?limit=1").json()[0]
    assert top["chemical_name"] == "Tirzepatide"
    assert top["share_pct"] == 9.42


def test_limit_validation():
    assert client.get("/medicines/top?limit=0").status_code == 422


def test_flagged_count():
    assert client.get("/antibiotics/flagged").json()["count"] == 231

def test_web_page_loads():
    response = client.get("/app")
    assert response.status_code == 200
    assert "NHS Prescribing Insights" in response.text