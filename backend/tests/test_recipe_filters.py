from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_filters") as c:
        yield c


def test_recipe_sorting_and_total_time_filter(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    fastest = client.get("/api/recipes?sort_by=fastest&max_total_time=20", headers=headers).json()["recipes"]
    assert len(fastest) >= 3
    times = [r["total_time_minutes"] for r in fastest]
    assert all(t <= 20 for t in times)
    assert times == sorted(times)

    fewest = client.get("/api/recipes?sort_by=fewest_missing", headers=headers).json()["recipes"]
    missing_counts = [r["missing_count"] for r in fewest]
    assert missing_counts == sorted(missing_counts)
