from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)
BASE = "/api/v1"


def test_company_financial_data_integration():
    profile = client.get(f"{BASE}/companies/TCS")
    assert profile.status_code == 200
    assert profile.json()["id"] == "TCS"

    for endpoint in ["profit-loss", "balance-sheet", "cash-flow", "ratios"]:
        response = client.get(f"{BASE}/companies/TCS/{endpoint}")
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "TCS"
        assert data["count"] > 0
        assert len(data["history"]) == data["count"]


def test_company_market_cap_integration():
    profile = client.get(f"{BASE}/companies/TCS")
    market_cap = client.get(f"{BASE}/market-cap/TCS")

    assert profile.status_code == 200
    assert market_cap.status_code == 200
    assert market_cap.json()["company"] == profile.json()["id"]
    assert market_cap.json()["count"] > 0


def test_company_peer_comparison_integration():
    profile = client.get(f"{BASE}/companies/TCS")
    peers = client.get(f"{BASE}/peers/company/TCS")

    assert profile.status_code == 200
    assert peers.status_code == 200
    assert peers.json()["company"] == profile.json()["id"]
    assert peers.json()["count"] > 0


def test_company_documents_integration():
    documents = client.get(
        f"{BASE}/documents",
        params={"ticker": "TCS", "limit": 10},
    )

    assert documents.status_code == 200
    data = documents.json()
    assert data["count"] > 0

    document_id = data["documents"][0]["id"]
    document = client.get(f"{BASE}/documents/{document_id}")

    assert document.status_code == 200
    assert document.json()["ticker"] == "TCS"
    assert document.json()["id"] == document_id


def test_sector_summary_integration():
    sectors = client.get(f"{BASE}/sectors")

    assert sectors.status_code == 200
    data = sectors.json()
    assert data["count"] > 0

    sector_name = data["sectors"][0]["broad_sector"]
    sector = client.get(f"{BASE}/sectors/{sector_name}")

    assert sector.status_code == 200
    assert sector.json()["broad_sector"] == sector_name


def test_peer_group_integration():
    groups = client.get(f"{BASE}/peers")

    assert groups.status_code == 200
    assert groups.json()["count"] > 0

    group_name = groups.json()["peer_groups"][0]["peer_group_name"]
    group = client.get(f"{BASE}/peers/{group_name}")

    assert group.status_code == 200
    assert group.json()["peer_group"] == group_name
    assert group.json()["count"] > 0


def test_portfolio_statistics_integration():
    response = client.get(f"{BASE}/portfolio/statistics")

    assert response.status_code == 200
    data = response.json()
    assert data["count"] > 0

    metric = data["statistics"][0]["metric"]
    filtered = client.get(
        f"{BASE}/portfolio/statistics",
        params={"metric": metric},
    )

    assert filtered.status_code == 200
    assert filtered.json()["count"] == 1
    assert filtered.json()["statistics"][0]["metric"] == metric


def test_invalid_resources_return_404():
    assert client.get(f"{BASE}/companies/INVALID_TICKER").status_code == 404
    assert client.get(f"{BASE}/market-cap/INVALID_TICKER").status_code == 404
    assert client.get(f"{BASE}/peers/company/INVALID_TICKER").status_code == 404
    assert client.get(f"{BASE}/peers/INVALID_PEER_GROUP").status_code == 404
    assert client.get(f"{BASE}/documents/999999999").status_code == 404
