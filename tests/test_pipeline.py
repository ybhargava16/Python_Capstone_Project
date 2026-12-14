import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import api
from database import CountryAlreadyExistsError, CountryDatabaseManager


@pytest.fixture
def db_manager(tmp_path: Path) -> CountryDatabaseManager:
    """Provide an isolated SQLite database manager for each test."""
    return CountryDatabaseManager(db_path=tmp_path / "test_countries.db")


@pytest.fixture
def client(db_manager: CountryDatabaseManager, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provide a FastAPI TestClient wired to the isolated test database."""
    monkeypatch.setattr(api, "db", db_manager)
    return TestClient(api.app)


# --- CountryDatabaseManager CRUD tests ---


def test_db_create_and_read(db_manager: CountryDatabaseManager) -> None:
    created = db_manager.create_country("Andorra", "Andorra la Vella", 84000, 468.0)
    assert created == {
        "country_name": "Andorra",
        "capital": "Andorra la Vella",
        "population": 84000,
        "area": 468.0,
    }

    fetched = db_manager.get_country("Andorra")
    assert fetched == created
    assert db_manager.get_all_countries() == [created]


def test_db_duplicate_primary_key_raises(db_manager: CountryDatabaseManager) -> None:
    db_manager.create_country("Afghanistan", "Kabul", 29121286, 647500.0)
    with pytest.raises(CountryAlreadyExistsError):
        db_manager.create_country("Afghanistan", "Kabul", 29121286, 647500.0)


def test_db_upsert_update_and_delete(db_manager: CountryDatabaseManager) -> None:
    db_manager.upsert_country("Albania", "Tirana", 2986952, 28748.0)
    db_manager.upsert_country("Albania", "Tirana", 3000000, 28748.0)
    assert db_manager.get_country("Albania")["population"] == 3000000

    updated = db_manager.update_country("Albania", capital="New Tirana", area=29000.0)
    assert updated == {
        "country_name": "Albania",
        "capital": "New Tirana",
        "population": 3000000,
        "area": 29000.0,
    }
    assert db_manager.update_country("MissingLand", capital="Nowhere") is None

    assert db_manager.delete_country("Albania") is True
    assert db_manager.delete_country("Albania") is False
    assert db_manager.get_country("Albania") is None


# --- FastAPI TestClient route tests ---


def test_api_crud_lifecycle(client: TestClient) -> None:
    assert client.get("/countries").json() == []

    payload = {
        "country_name": "United Arab Emirates",
        "capital": "Abu Dhabi",
        "population": 4975593,
        "area": 82880.0,
    }
    create_resp = client.post("/countries", json=payload)
    assert create_resp.status_code == 201
    assert create_resp.json() == payload

    dup_resp = client.post("/countries", json=payload)
    assert dup_resp.status_code == 409

    list_resp = client.get("/countries")
    assert list_resp.status_code == 200
    assert list_resp.json() == [payload]

    get_resp = client.get("/countries/United Arab Emirates")
    assert get_resp.status_code == 200
    assert get_resp.json()["capital"] == "Abu Dhabi"

    put_resp = client.put(
        "/countries/United Arab Emirates",
        json={"population": 5000000},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["population"] == 5000000
    assert put_resp.json()["capital"] == "Abu Dhabi"

    del_resp = client.delete("/countries/United Arab Emirates")
    assert del_resp.status_code == 200
    assert client.get("/countries/United Arab Emirates").status_code == 404


def test_api_not_found_routes(client: TestClient) -> None:
    assert client.get("/countries/NoSuchCountry").status_code == 404
    assert client.put("/countries/NoSuchCountry", json={"capital": "X"}).status_code == 404
    assert client.delete("/countries/NoSuchCountry").status_code == 404


@pytest.mark.parametrize("blank_name", ["", "   ", "\t\n"])
def test_api_rejects_blank_country_name(client: TestClient, blank_name: str) -> None:
    resp = client.post(
        "/countries",
        json={
            "country_name": blank_name,
            "capital": "Capital",
            "population": 1000,
            "area": 10.0,
        },
    )
    assert resp.status_code == 422
