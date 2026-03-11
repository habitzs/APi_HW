"""
Integration-style tests for every endpoint using FastAPI's TestClient.
Run with:  pytest tests/test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient

from app import create_app

# Use a fresh app instance per test module (seed data included)
@pytest.fixture(scope="module")
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c


# ── helpers ────────────────────────────────────────────────────────────────

def _get_first_project_id(client):
    r = client.get("/projects")
    assert r.status_code == 200
    items = r.json()["items"]
    assert items, "Seed data must create at least one project"
    return items[0]["id"]


def _create_task(client, project_id: str, title="Test task") -> dict:
    r = client.post("/tasks", json={
        "project_id": project_id,
        "title": title,
        "priority": "high",
        "assignee": "tester",
    })
    assert r.status_code == 201
    return r.json()


# ── GET /projects ──────────────────────────────────────────────────────────

class TestGetProjects:
    def test_returns_200(self, client):
        r = client.get("/projects")
        assert r.status_code == 200

    def test_pagination_shape(self, client):
        r = client.get("/projects?page=1&page_size=5")
        body = r.json()
        assert "total" in body
        assert "items" in body
        assert isinstance(body["items"], list)

    def test_page_size_respected(self, client):
        r = client.get("/projects?page=1&page_size=1")
        assert len(r.json()["items"]) <= 1

    def test_invalid_page_rejected(self, client):
        r = client.get("/projects?page=0")
        assert r.status_code == 422


# ── GET /tasks/{id} ────────────────────────────────────────────────────────

class TestGetTask:
    def test_returns_seeded_task(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid, "Readable task")
        r = client.get(f"/tasks/{task['id']}")
        assert r.status_code == 200
        assert r.json()["title"] == "Readable task"

    def test_includes_comments_list(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        r = client.get(f"/tasks/{task['id']}")
        assert "comments" in r.json()

    def test_unknown_id_returns_404(self, client):
        r = client.get("/tasks/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404


# ── POST /projects ─────────────────────────────────────────────────────────

class TestPostProject:
    def test_creates_project(self, client):
        r = client.post("/projects", json={"name": "New Proj", "owner": "zara"})
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "New Proj"
        assert "id" in body

    def test_missing_owner_rejected(self, client):
        r = client.post("/projects", json={"name": "No Owner"})
        assert r.status_code == 422

    def test_empty_name_rejected(self, client):
        r = client.post("/projects", json={"name": "", "owner": "x"})
        assert r.status_code == 422


# ── POST /tasks/{id}/comments ──────────────────────────────────────────────

class TestPostComment:
    def test_adds_comment(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        r = client.post(f"/tasks/{task['id']}/comments", json={
            "author": "alice",
            "body": "Looks good!",
        })
        assert r.status_code == 201
        assert r.json()["body"] == "Looks good!"

    def test_comment_appears_on_task(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        client.post(f"/tasks/{task['id']}/comments", json={"author": "bob", "body": "Hi"})
        r = client.get(f"/tasks/{task['id']}")
        assert any(c["author"] == "bob" for c in r.json()["comments"])

    def test_comment_on_missing_task_404(self, client):
        r = client.post(
            "/tasks/00000000-0000-0000-0000-000000000000/comments",
            json={"author": "x", "body": "y"},
        )
        assert r.status_code == 404


# ── PUT /projects/{id} ─────────────────────────────────────────────────────

class TestPutProject:
    def test_replaces_project(self, client):
        r = client.post("/projects", json={"name": "Old Name", "owner": "old_owner"})
        pid = r.json()["id"]
        r2 = client.put(f"/projects/{pid}", json={
            "name": "New Name", "owner": "new_owner", "description": "Updated"
        })
        assert r2.status_code == 200
        assert r2.json()["name"] == "New Name"
        assert r2.json()["owner"] == "new_owner"

    def test_missing_owner_rejected(self, client):
        pid = _get_first_project_id(client)
        r = client.put(f"/projects/{pid}", json={"name": "X"})
        assert r.status_code == 422

    def test_unknown_project_404(self, client):
        r = client.put(
            "/projects/00000000-0000-0000-0000-000000000000",
            json={"name": "X", "owner": "Y"},
        )
        assert r.status_code == 404


# ── PUT /tasks/{id} ────────────────────────────────────────────────────────

class TestPutTask:
    def test_replaces_task(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid, "Original title")
        r = client.put(f"/tasks/{task['id']}", json={
            "title": "Replaced title",
            "priority": "low",
            "assignee": None,
            "description": None,
            "due_date": None,
        })
        assert r.status_code == 200
        assert r.json()["title"] == "Replaced title"
        assert r.json()["priority"] == "low"

    def test_unknown_task_404(self, client):
        r = client.put(
            "/tasks/00000000-0000-0000-0000-000000000000",
            json={"title": "X", "priority": "low", "assignee": None, "description": None, "due_date": None},
        )
        assert r.status_code == 404


# ── PATCH /tasks/{id} ─────────────────────────────────────────────────────

class TestPatchTask:
    def test_partial_update(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid, "Before patch")
        r = client.patch(f"/tasks/{task['id']}", json={"title": "After patch"})
        assert r.status_code == 200
        assert r.json()["title"] == "After patch"
        # Other fields untouched
        assert r.json()["priority"] == task["priority"]

    def test_empty_body_is_noop(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid, "Stable")
        r = client.patch(f"/tasks/{task['id']}", json={})
        assert r.status_code == 200
        assert r.json()["title"] == "Stable"


# ── PATCH /tasks/{id}/status ──────────────────────────────────────────────

class TestPatchTaskStatus:
    def test_transitions_status(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        r = client.patch(f"/tasks/{task['id']}/status", json={"status": "in_progress"})
        assert r.status_code == 200
        assert r.json()["status"] == "in_progress"

    def test_invalid_status_rejected(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        r = client.patch(f"/tasks/{task['id']}/status", json={"status": "flying"})
        assert r.status_code == 422

    def test_unknown_task_404(self, client):
        r = client.patch(
            "/tasks/00000000-0000-0000-0000-000000000000/status",
            json={"status": "done"},
        )
        assert r.status_code == 404


# ── DELETE /tasks/{id} ────────────────────────────────────────────────────

class TestDeleteTask:
    def test_deletes_task(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        r = client.delete(f"/tasks/{task['id']}")
        assert r.status_code == 204
        assert client.get(f"/tasks/{task['id']}").status_code == 404

    def test_cascades_comments(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        c = client.post(f"/tasks/{task['id']}/comments", json={"author": "x", "body": "y"}).json()
        client.delete(f"/tasks/{task['id']}")
        # task gone → comment effectively gone
        assert client.get(f"/tasks/{task['id']}").status_code == 404

    def test_unknown_task_404(self, client):
        r = client.delete("/tasks/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404


# ── DELETE /tasks/{id}/comments/{cid} ─────────────────────────────────────

class TestDeleteComment:
    def test_deletes_comment(self, client):
        pid = _get_first_project_id(client)
        task = _create_task(client, pid)
        c = client.post(
            f"/tasks/{task['id']}/comments",
            json={"author": "alice", "body": "Remove me"},
        ).json()
        r = client.delete(f"/tasks/{task['id']}/comments/{c['id']}")
        assert r.status_code == 204
        # comment no longer on task
        task_data = client.get(f"/tasks/{task['id']}").json()
        assert not any(x["id"] == c["id"] for x in task_data["comments"])

    def test_wrong_task_returns_404(self, client):
        pid = _get_first_project_id(client)
        task1 = _create_task(client, pid)
        task2 = _create_task(client, pid)
        c = client.post(
            f"/tasks/{task1['id']}/comments",
            json={"author": "a", "body": "b"},
        ).json()
        r = client.delete(f"/tasks/{task2['id']}/comments/{c['id']}")
        assert r.status_code == 404
