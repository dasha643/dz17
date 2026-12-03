import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typing import Dict, Any, List

from app.main import app, Base, get_db


SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """функція для отримання сесії тестової БД"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database() -> None:
    """створює таблиці перед кожним тестом і видаляє їх після"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_user() -> Dict[str, str]:
    """повертає словник із тестовими даними користувача"""
    return {"name": "John Doe", "email": "john@example.com", "password": "secretpassword"}


@pytest.fixture
def created_user(sample_user: Dict[str, str]) -> Dict[str, Any]:
    """створює користувача в тестовій БД і повертає його дані"""
    response = client.post("/users", json=sample_user)
    return response.json()


def test_create_user_success(sample_user: Dict[str, str]) -> None:
    """перевірка успішної реєстрації користувача"""
    response = client.post("/users", json=sample_user)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == sample_user["name"]
    assert data["email"] == sample_user["email"]
    assert "id" in data
    assert "password" not in data


def test_create_user_duplicate_email(sample_user: Dict[str, str], created_user: Dict[str, Any]) -> None:
    """перевірка помилки при спробі зареєструвати існуючий email"""
    response = client.post("/users", json=sample_user)

    assert response.status_code == 400
    assert response.json()["detail"] == "цей email використовується"


@pytest.mark.parametrize("invalid_email", [
    "plainaddress",
    "@missingusername.com",
    "username@.com",
    "username@domain"
])
def test_create_user_invalid_emails_parametrized(invalid_email: str) -> None:
    """перевірка валідації некоректних email"""
    payload = {"name": "Test", "email": invalid_email, "password": "password123"}
    response = client.post("/users", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize("short_password", ["1", "12", "123", "12345"])
def test_create_user_short_passwords_parametrized(short_password: str) -> None:
    """перевірка занадто коротких паролів"""
    payload = {"name": "Test", "email": "test@test.com", "password": short_password}
    response = client.post("/users", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize("short_name", ["", "A"])
def test_create_user_short_names_parametrized(short_name: str) -> None:
    """перевірка занадто коротких імен"""
    payload = {"name": short_name, "email": "test@test.com", "password": "password123"}
    response = client.post("/users", json=payload)
    assert response.status_code == 422


def test_create_user_missing_fields() -> None:
    """перевірка помилки, якщо не надіслано обов'язкові поля"""
    response = client.post("/users", json={"name": "Test"})
    assert response.status_code == 422


def test_get_users_empty() -> None:
    """перевірка отримання пустого списку користувачів"""
    response = client.get("/users")
    assert response.status_code == 200
    assert response.json() == []


def test_get_users_with_data(created_user: Dict[str, Any]) -> None:
    """перевірка отримання списку, коли в базі є користувач"""
    response = client.get("/users")
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_user_by_id(created_user: Dict[str, Any]) -> None:
    """перевірка успішного отримання користувача за ID"""
    user_id = created_user["id"]
    response = client.get(f"/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["email"] == created_user["email"]


def test_get_user_not_found() -> None:
    """перевірка відсутності користувача"""
    response = client.get("/users/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "користувача не знайдено"


def test_get_user_invalid_id_type() -> None:
    """перевірка неправильного запиту, коли ID не є числом"""
    response = client.get("/users/abc")
    assert response.status_code == 422


def test_update_user_name(created_user: Dict[str, Any]) -> None:
    """перевірка успішного оновлення імені"""
    user_id = created_user["id"]
    response = client.put(f"/users/{user_id}", json={"name": "Jane Doe"})

    assert response.status_code == 200
    assert response.json()["name"] == "Jane Doe"
    assert response.json()["email"] == created_user["email"]


def test_update_user_email(created_user: Dict[str, Any]) -> None:
    """перевірка успішного оновлення email"""
    user_id = created_user["id"]
    response = client.put(f"/users/{user_id}", json={"email": "new@example.com"})

    assert response.status_code == 200
    assert response.json()["email"] == "new@example.com"


def test_update_user_duplicate_email(created_user: Dict[str, Any]) -> None:
    """перевірка помилки при оновленні на вже зайнятий email"""
    client.post("/users", json={"name": "Second", "email": "second@example.com", "password": "password123"})
    user_id = created_user["id"]

    response = client.put(f"/users/{user_id}", json={"email": "second@example.com"})
    assert response.status_code == 400
    assert response.json()["detail"] == "цей email використовується"


def test_update_user_not_found() -> None:
    """перевірка оновлення неіснуючого користувача"""
    response = client.put("/users/9999", json={"name": "Ghost"})
    assert response.status_code == 404


def test_update_user_invalid_data(created_user: Dict[str, Any]) -> None:
    """перевірка оновлення з невалідними даними"""
    user_id = created_user["id"]
    response = client.put(f"/users/{user_id}", json={"email": "bad-email"})
    assert response.status_code == 422


def test_delete_user(created_user: Dict[str, Any]) -> None:
    """перевірка успішного видалення користувача та його відсутності після цього"""
    user_id = created_user["id"]
    response = client.delete(f"/users/{user_id}")
    assert response.status_code == 204

    get_response = client.get(f"/users/{user_id}")
    assert get_response.status_code == 404


def test_delete_user_not_found() -> None:
    """перевірка видалення неіснуючого користувача"""
    response = client.delete("/users/9999")
    assert response.status_code == 404


def test_database_isolation_1() -> None:
    """БД має бути порожньою на початку тесту"""
    assert client.get("/users").json() == []


def test_database_isolation_2() -> None:
    """БД має бути пустою"""
    assert client.get("/users").json() == []


def test_response_content_type(sample_user: Dict[str, str]) -> None:
    """перевірка, що сервер повертає формат JSON"""
    response = client.post("/users", json=sample_user)
    assert "application/json" in response.headers["content-type"]


def test_password_not_returned_in_list(created_user: Dict[str, Any]) -> None:
    """перевірка, що пароль не повинен бути у списку користувачів"""
    response = client.get("/users")
    assert "password" not in response.json()[0]