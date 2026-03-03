import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import app, get_db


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


class TestSalaryCalculation:
    """Test salary calculation endpoint"""

    def test_calculate_salary_india(self, client):
        """Test salary calculation for India (10% TDS deduction)"""
        # Create an employee in India
        payload = {
            "full_name": "Raj Kumar",
            "job_title": "Engineer",
            "country": "India",
            "salary": 100000.0,
        }
        create_response = client.post("/employees", json=payload)
        employee_id = create_response.json()["id"]

        # Calculate salary
        response = client.get(f"/employees/{employee_id}/salary-calculation")
        assert response.status_code == 200
        data = response.json()
        assert data["gross_salary"] == 100000.0
        assert data["deductions"] == 10000.0  # 10% of 100000
        assert data["net_salary"] == 90000.0
        assert data["country"] == "India"

    def test_calculate_salary_united_states(self, client):
        """Test salary calculation for United States (12% TDS deduction)"""
        # Create an employee in US
        payload = {
            "full_name": "John Smith",
            "job_title": "Developer",
            "country": "United States",
            "salary": 100000.0,
        }
        create_response = client.post("/employees", json=payload)
        employee_id = create_response.json()["id"]

        # Calculate salary
        response = client.get(f"/employees/{employee_id}/salary-calculation")
        assert response.status_code == 200
        data = response.json()
        assert data["gross_salary"] == 100000.0
        assert data["deductions"] == 12000.0  # 12% of 100000
        assert data["net_salary"] == 88000.0
        assert data["country"] == "United States"

    def test_calculate_salary_other_countries(self, client):
        """Test salary calculation for other countries (no deductions)"""
        # Create an employee in Germany
        payload = {
            "full_name": "Hans Mueller",
            "job_title": "Manager",
            "country": "Germany",
            "salary": 100000.0,
        }
        create_response = client.post("/employees", json=payload)
        employee_id = create_response.json()["id"]

        # Calculate salary
        response = client.get(f"/employees/{employee_id}/salary-calculation")
        assert response.status_code == 200
        data = response.json()
        assert data["gross_salary"] == 100000.0
        assert data["deductions"] == 0.0  # No deductions
        assert data["net_salary"] == 100000.0
        assert data["country"] == "Germany"

    def test_calculate_salary_nonexistent_employee(self, client):
        """Test salary calculation for non-existent employee"""
        response = client.get("/employees/9999/salary-calculation")
        assert response.status_code == 404
