import copy
import pytest
from fastapi.testclient import TestClient

from src import app

# create a client once for all tests
client = TestClient(app.app)

@pytest.fixture(autouse=True)
def reset_activities():
    """Reset the in-memory activities dict before each test.

    Arrange step for all tests: make sure we start from a known state.  Since
    the application mutates the global `activities` dictionary, we take a deep
    copy of the original data and restore it after the test finishes.
    """
    original = copy.deepcopy(app.activities)
    yield
    app.activities = copy.deepcopy(original)


def test_root_redirect():
    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities():
    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, dict)
    # check one of the prepopulated activities exists
    assert "Chess Club" in data
    assert "participants" in data["Chess Club"]


def test_successful_signup():
    # Arrange
    email = "newstudent@mergington.edu"
    activity = "Chess Club"

    # Act
    resp = client.post(f"/activities/{activity}/signup", params={"email": email})

    # Assert
    assert resp.status_code == 200
    assert "Signed up" in resp.json()["message"]
    # internal state should have been updated
    assert email in app.activities[activity]["participants"]


def test_duplicate_signup_fails():
    # Arrange
    activity = "Programming Class"
    email = app.activities[activity]["participants"][0]

    # Act
    resp = client.post(f"/activities/{activity}/signup", params={"email": email})

    # Assert
    assert resp.status_code == 400
    assert "already signed up" in resp.json()["detail"]
    # original list unchanged
    assert app.activities[activity]["participants"].count(email) == 1


def test_successful_unregister():
    # Arrange
    activity = "Gym Class"
    email = app.activities[activity]["participants"][0]

    # Act
    resp = client.delete(f"/activities/{activity}/signup", params={"email": email})

    # Assert
    assert resp.status_code == 200
    assert "Unregistered" in resp.json()["message"]
    assert email not in app.activities[activity]["participants"]


def test_unregister_nonexistent_student():
    # Arrange
    activity = "Drama Club"
    email = "ghost@mergington.edu"

    # Act
    resp = client.delete(f"/activities/{activity}/signup", params={"email": email})

    # Assert
    assert resp.status_code == 404
    assert "not signed up" in resp.json()["detail"]
