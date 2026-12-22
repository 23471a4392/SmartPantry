from fastapi.testclient import TestClient
import pytest

from tests.db_support import isolated_test_client


@pytest.fixture(scope="module")
def client():
    with isolated_test_client("test_recipe_sorting_matrix") as c:
        yield c


def test_recipe_sort_modes_and_max_total_time_filter(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "maya@smartpantry.local", "password": "SmartPantry123!"}).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    fastest = client.get("/api/recipes?sort_by=fastest", headers=headers).json()["recipes"]
    times = [r["total_time_minutes"] for r in fastest]
    assert times == sorted(times)

    fewest = client.get("/api/recipes?sort_by=fewest_missing", headers=headers).json()["recipes"]
    missing = [r["missing_count"] for r in fewest]
    assert missing == sorted(missing)

    highest = client.get("/api/recipes?sort_by=highest_match", headers=headers).json()["recipes"]
    pcts = [r["availability_percentage"] for r in highest]
    assert pcts == sorted(pcts, reverse=True)

    quick = client.get("/api/recipes?max_total_time=20", headers=headers).json()["recipes"]
    assert len(quick) > 0
    assert all(r["total_time_minutes"] <= 20 for r in quick)
