import psycopg
from unittest.mock import patch
import os

os.environ["DB_NAME"] = "task_manager_test"
from fastapi.testclient import TestClient
from fastapi import HTTPException
from main import app, get_current_user, verify_token, JWT_SECRET, pool
import jwt
from datetime import datetime, timedelta, timezone

client = TestClient(app)

app.dependency_overrides[get_current_user] = lambda: {
    "id": 1,
    "username": "testuser",
    "email": "test@example.com"
}

import pytest


@pytest.fixture
def test_task():
    response = client.post(
        "/tasks",
        json={
            "title": "Temporary test task",
            "completed": False
        }
    )

    task_id = response.json()["task"]["id"]

    yield task_id

    client.delete(f"/tasks/{task_id}")


def test_read_tasks():
    response = client.get("/tasks")

    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_create_task():
    response = client.post(
        "/tasks",
        json={
            "title": "Learn automated testing",
            "completed": False
        }
    )

    print(response.json())

    data = response.json()

    assert response.status_code == 201
    assert data["task"]["title"] == "Learn automated testing"
    assert data["task"]["completed"] == False
    assert "id" in data["task"]

def test_read_task(test_task):
    response = client.get(f"/tasks/{test_task}")

    assert response.status_code == 200

def test_task_not_found():
    response = client.get("/tasks/99999")

    assert response.status_code == 404

def test_update_task(test_task):
    response = client.put(f"/tasks/{test_task}", 
        json= {
            "title": "Learn automated testing properly",
            "completed": True
        }
    )

    data = response.json()

    assert response.status_code == 200
    assert data["task"]["title"] == "Learn automated testing properly"
    assert data["task"]["completed"] == True

def test_patch_task(test_task):
    response = client.patch(f"/tasks/{test_task}", 
        json= {
            "title": "Master automated testing"
        }
    )

    data = response.json()

    assert response.status_code == 200
    assert data["task"]["title"] == "Master automated testing"
    assert data["task"]["completed"] == False

def test_delete_task(test_task):
    response = client.delete(f"/tasks/{test_task}")

    assert response.status_code == 200
    assert client.get(f"/tasks/{test_task}").status_code == 404

def test_create_task_without_title():
    response = client.post(
        "/tasks",
        json={
            "completed": False
        }
    )

    assert response.status_code == 422

def test_create_task_invalid_completed():
    response = client.post(
        "/tasks",
        json={
            "title": "Learn testing",
            "completed": "maybe"
        }
    )

    assert response.status_code == 422

def test_update_task_not_found():
    response = client.put(
        "/tasks/99999",
        json={
            "title": "Updated task",
            "completed": True
        }
    )

    assert response.status_code == 404

def test_patch_task_not_found():
    response = client.patch(
        "/tasks/99999",
        json={
            "title": "Updated title"
        }
    )

    assert response.status_code == 404

def test_delete_task_not_found():
    response = client.delete("/tasks/99999")

    assert response.status_code == 404


def test_create_task_database_error():
    with patch("main.pool.connection") as mock_pool_connection:
        mock_connection = mock_pool_connection.return_value.__enter__.return_value

        mock_connection.cursor.return_value.execute.side_effect = psycopg.Error(
            "Simulated database error"
        )

        response = client.post(
            "/tasks",
            json={
                "title": "Test database error",
                "completed": False
            }
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "A database error occurred"

def test_update_task_database_error(test_task):
    with patch("main.pool.connection") as mock_pool_connection:
        mock_connection = mock_pool_connection.return_value.__enter__.return_value

        mock_connection.cursor.return_value.execute.side_effect = psycopg.Error(
            "Simulated database error"
        )

        response = client.put(
            f"/tasks/{test_task}",
            json={
                "title": "Updated task",
                "completed": True
            }
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "A database error occurred"

def test_patch_task_database_error(test_task):
    with patch("main.pool.connection") as mock_pool_connection:
        mock_connection = mock_pool_connection.return_value.__enter__.return_value

        mock_connection.cursor.return_value.execute.side_effect = psycopg.Error(
            "Simulated database error"
        )

        response = client.patch(
            f"/tasks/{test_task}",
            json={
                "title": "Updated task"
            }
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "A database error occurred"

def test_delete_task_database_error(test_task):
    with patch("main.pool.connection") as mock_pool_connection:
        mock_connection = mock_pool_connection.return_value.__enter__.return_value

        mock_connection.cursor.return_value.execute.side_effect = psycopg.Error(
            "Simulated database error"
        )

        response = client.delete(
            f"/tasks/{test_task}"
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "A database error occurred"

def test_read_task_database_error(test_task):
    with patch("main.pool.connection") as mock_pool_connection:
        mock_connection = mock_pool_connection.return_value.__enter__.return_value

        mock_connection.cursor.return_value.execute.side_effect = psycopg.Error(
            "Simulated database error"
        )

        response = client.get(
            f"/tasks/{test_task}"
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "A database error occurred"

def test_read_tasks_database_error():
    with patch("main.pool.connection") as mock_pool_connection:
        mock_connection = mock_pool_connection.return_value.__enter__.return_value

        mock_connection.cursor.return_value.execute.side_effect = psycopg.Error(
            "Simulated database error"
        )

        response = client.get("/tasks")

    assert response.status_code == 500
    assert response.json()["detail"] == "A database error occurred"


def test_missing_token():
    app.dependency_overrides.clear()

    response = client.get("/tasks")

    assert response.status_code == 401

    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "testuser",
        "email": "test@example.com"
    }

def test_invalid_token():
    app.dependency_overrides.clear()

    response = client.get(
        "/tasks",
        headers={"Authorization": "Bearer ABC123XYZ"}
    )

    assert response.status_code == 401

    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "testuser",
        "email": "test@example.com"
    }

def test_expired_token():
    token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1)
        },
        JWT_SECRET,
        algorithm="HS256"
    )

    with pytest.raises(HTTPException) as exc_info:
        verify_token(token)

    assert exc_info.value.status_code == 401

def test_invalid_signature():
    token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
        },
        "wrong_secret_for_testing_only_32_bytes",
        algorithm="HS256"
    )

    with pytest.raises(HTTPException) as exc_info:
        verify_token(token)

    assert exc_info.value.status_code == 401


def test_cannot_read_another_users_task():
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO users (username, email, hashed_password)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("fred_test", "fred_test@example.com", "test_hash"))

            fred_id = cursor.fetchone()["id"]

            cursor.execute("""
                INSERT INTO tasks (title, completed, user_id)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("Fred's private task", False, fred_id))

            fred_task_id = cursor.fetchone()["id"]

        finally:
            cursor.close()

    try:
        response = client.get(f"/tasks/{fred_task_id}")

        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"

    finally:
        with pool.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "DELETE FROM tasks WHERE user_id = %s",
                    (fred_id,)
                )
                cursor.execute(
                    "DELETE FROM users WHERE id = %s",
                    (fred_id,)
                )
            finally:
                cursor.close()

def test_cannot_update_another_users_task():
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO users (username, email, hashed_password)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("fred_test", "fred_test@example.com", "test_hash"))

            fred_id = cursor.fetchone()["id"]

            cursor.execute("""
                INSERT INTO tasks (title, completed, user_id)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("Fred's private task", False, fred_id))

            fred_task_id = cursor.fetchone()["id"]

        finally:
            cursor.close()

    try:
        response = client.put(
            f"/tasks/{fred_task_id}",
            json={
                "title": "Hacked task",
                "completed": True
            }
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"

    finally:
        with pool.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "DELETE FROM tasks WHERE user_id = %s",
                    (fred_id,)
                )
                cursor.execute(
                    "DELETE FROM users WHERE id = %s",
                    (fred_id,)
                )
            finally:
                cursor.close()


def test_cannot_delete_another_users_task():
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO users (username, email, hashed_password)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("fred_test", "fred_test@example.com", "test_hash"))

            fred_id = cursor.fetchone()["id"]

            cursor.execute("""
                INSERT INTO tasks (title, completed, user_id)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("Fred's private task", False, fred_id))

            fred_task_id = cursor.fetchone()["id"]

        finally:
            cursor.close()

    try:
        response = client.delete(f"/tasks/{fred_task_id}")

        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"

    finally:
        with pool.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "DELETE FROM tasks WHERE user_id = %s",
                    (fred_id,)
                )
                cursor.execute(
                    "DELETE FROM users WHERE id = %s",
                    (fred_id,)
                )
            finally:
                cursor.close()

def test_read_only_own_tasks():
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO users (username, email, hashed_password)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("fred_test", "fred_test@example.com", "test_hash"))

            fred_id = cursor.fetchone()["id"]

            cursor.execute("""
                INSERT INTO tasks (title, completed, user_id)
                VALUES (%s, %s, %s)
                RETURNING id
            """, ("Fred's private task", False, fred_id))

            fred_task_id = cursor.fetchone()["id"]

        finally:
            cursor.close()

    try:
        response = client.get("/tasks")

        assert response.status_code == 200

        returned_task_ids = [task["id"] for task in response.json()]

        assert fred_task_id not in returned_task_ids

    finally:
        with pool.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "DELETE FROM tasks WHERE user_id = %s",
                    (fred_id,)
                )
                cursor.execute(
                    "DELETE FROM users WHERE id = %s",
                    (fred_id,)
                )
            finally:
                cursor.close()