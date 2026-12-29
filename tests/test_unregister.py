import pytest


@pytest.fixture
def activities(monkeypatch):
    data = {
        "Chess Club": {"participants": ["a@example.com", "b@example.com", "a@example.com"]},
        "Art Club": {"participants": ["a@example.com"]},
    }
    monkeypatch.setattr("src.app.activities", data)
    return data


def test_unregister_removes_all_matching_entries_only_from_selected_activity(client, activities):
    response = client.delete("/activities/Chess%20Club/signup", params={"email": "a@example.com"})

    assert response.status_code == 200
    assert activities["Chess Club"]["participants"] == ["b@example.com"]
    assert activities["Art Club"]["participants"] == ["a@example.com"]
    assert client.get("/activities").json()["Chess Club"]["participants"] == ["b@example.com"]


@pytest.mark.parametrize(
    ("activity", "email"),
    [("Unknown", "a@example.com"), ("Chess Club", "missing@example.com")],
)
def test_missing_activity_and_participant_return_404(client, activities, activity, email):
    response = client.delete(f"/activities/{activity}/signup", params={"email": email})

    assert response.status_code == 404
    assert len(activities["Chess Club"]["participants"]) == 3
