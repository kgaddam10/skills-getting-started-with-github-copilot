import pytest


@pytest.fixture
def activities(monkeypatch):
    data = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 12,
            "participants": ["existing@example.com"],
        },
        "Art Club": {
            "description": "Make art",
            "schedule": "Wednesdays",
            "max_participants": 10,
            "participants": [],
        },
    }
    monkeypatch.setattr("src.app.activities", data)
    return data


def test_root_redirects_to_static_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"
    index = client.get(response.headers["location"])
    assert index.status_code == 200
    assert "text/html" in index.headers["content-type"]
    assert "Mergington High School" in index.text


def test_get_activities_returns_activity_details(client, activities):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activities


def test_signup_updates_only_the_selected_activity(client, activities):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Signed up new@example.com for Chess Club"
    updated = client.get("/activities").json()
    assert updated["Chess Club"]["participants"] == ["existing@example.com", "new@example.com"]
    assert updated["Art Club"]["participants"] == []


def test_signup_allows_participant_in_a_different_activity(client, activities):
    response = client.post(
        "/activities/Art%20Club/signup", params={"email": "existing@example.com"}
    )

    assert response.status_code == 200
    assert activities["Art Club"]["participants"] == ["existing@example.com"]
    assert activities["Chess Club"]["participants"] == ["existing@example.com"]


def test_duplicate_signup_is_rejected_without_changing_participants(client, activities):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "existing@example.com"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert activities["Chess Club"]["participants"] == ["existing@example.com"]


def test_signup_for_unknown_activity_is_rejected(client, activities):
    response = client.post(
        "/activities/Unknown/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
    assert activities["Chess Club"]["participants"] == ["existing@example.com"]
    assert activities["Art Club"]["participants"] == []


@pytest.mark.parametrize("method", ["POST", "DELETE"])
def test_signup_and_unregister_require_email(client, activities, method):
    response = client.request(method, "/activities/Chess%20Club/signup")

    assert response.status_code == 422
    assert activities["Chess Club"]["participants"] == ["existing@example.com"]
