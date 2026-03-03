import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.main import app, get_db


SQLALCHEMY_DATABASE_URL = "sqlite:///./test_metrics.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


class TestSalaryMetrics:
    """Test salary metrics endpoints"""

    @pytest.fixture(autouse=True)
    def setup_employees(self):
        """Setup test data before each test"""
        # Create multiple employees in different countries
        employees_data = [
            {
                "full_name": "Raj Kumar",
                "job_title": "Senior Engineer",
                "country": "India",
                "salary": 80000.0,
            },
            {
                "full_name": "Priya Singh",
                "job_title": "Data Scientist",
                "country": "India",
                "salary": 100000.0,
            },
            {
                "full_name": "John Smith",
                "job_title": "Senior Engineer",
                "country": "United States",
                "salary": 120000.0,
            },
            {
                "full_name": "Jane Doe",
                "job_title": "Product Manager",
                "country": "United States",
                "salary": 110000.0,
            },
            {
                "full_name": "Hans Mueller",
                "job_title": "Designer",
                "country": "Germany",
                "salary": 70000.0,
            },
        ]

        for employee in employees_data:
            client.post("/employees", json=employee)

    def test_get_salary_metrics_by_country(self):
        """Test getting salary metrics for a specific country"""
        response = client.get("/salary-metrics/country/India")
        assert response.status_code == 200
        data = response.json()
        assert data["country"] == "India"
        assert data["min_salary"] == 80000.0
        assert data["max_salary"] == 100000.0
        assert data["average_salary"] == 90000.0

    def test_get_salary_metrics_by_country_nonexistent(self):
        """Test getting salary metrics for non-existent country"""
        response = client.get("/salary-metrics/country/NonExistentCountry")
        assert response.status_code == 404

    def test_get_salary_metrics_by_job_title(self):
        """Test getting salary metrics for a specific job title"""
        response = client.get("/salary-metrics/job-title/Senior%20Engineer")
        assert response.status_code == 200
        data = response.json()
        assert data["job_title"] == "Senior Engineer"
        assert data["average_salary"] == 100000.0  # (80000 + 120000) / 2

    def test_get_salary_metrics_by_job_title_nonexistent(self):
        """Test getting salary metrics for non-existent job title"""
        response = client.get("/salary-metrics/job-title/NonExistentJobTitle")
        assert response.status_code == 404

    def test_get_salary_metrics_by_country_single_employee(self):
        """Test metrics with only one employee in the country"""
        response = client.get("/salary-metrics/country/Germany")
        assert response.status_code == 200
        data = response.json()
        assert data["country"] == "Germany"
        assert data["min_salary"] == 70000.0
        assert data["max_salary"] == 70000.0
        assert data["average_salary"] == 70000.0
