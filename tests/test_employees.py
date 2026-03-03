import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import app, get_db
from app.models import Employee


@pytest.fixture(scope="function")
def db():
    # Use in-memory SQLite for testing
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield SessionLocal
    
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db):
    return TestClient(app)


class TestEmployeeCRUD:
    """Test Employee CRUD operations"""

    def test_create_employee(self, client):
        """Test creating a new employee"""
        payload = {
            "full_name": "John Doe",
            "job_title": "Software Engineer",
            "country": "India",
            "salary": 60000.0,
        }
        response = client.post("/employees", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["full_name"] == "John Doe"
        assert data["job_title"] == "Software Engineer"
        assert data["country"] == "India"
        assert data["salary"] == 60000.0
        assert "id" in data

    def test_get_employee(self, client):
        """Test retrieving an employee by ID"""
        # Create an employee first
        payload = {
            "full_name": "Jane Doe",
            "job_title": "Product Manager",
            "country": "United States",
            "salary": 80000.0,
        }
        create_response = client.post("/employees", json=payload)
        employee_id = create_response.json()["id"]

        # Get the employee
        response = client.get(f"/employees/{employee_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == employee_id
        assert data["full_name"] == "Jane Doe"

    def test_get_nonexistent_employee(self, client):
        """Test retrieving a non-existent employee"""
        response = client.get("/employees/9999")
        assert response.status_code == 404

    def test_list_employees(self, client):
        """Test listing all employees"""
        response = client.get("/employees")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_update_employee(self, client):
        """Test updating an employee"""
        # Create an employee first
        payload = {
            "full_name": "Bob Smith",
            "job_title": "Developer",
            "country": "Germany",
            "salary": 70000.0,
        }
        create_response = client.post("/employees", json=payload)
        employee_id = create_response.json()["id"]

        # Update the employee
        update_payload = {"salary": 75000.0}
        response = client.put(f"/employees/{employee_id}", json=update_payload)
        assert response.status_code == 200
        data = response.json()
        assert data["salary"] == 75000.0

    def test_delete_employee(self, client):
        """Test deleting an employee"""
        # Create an employee first
        payload = {
            "full_name": "Alice Johnson",
            "job_title": "QA Engineer",
            "country": "Canada",
            "salary": 65000.0,
        }
        create_response = client.post("/employees", json=payload)
        employee_id = create_response.json()["id"]

        # Delete the employee
        response = client.delete(f"/employees/{employee_id}")
        assert response.status_code == 204

        # Verify deletion
        get_response = client.get(f"/employees/{employee_id}")
        assert get_response.status_code == 404
