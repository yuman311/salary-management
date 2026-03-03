from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import Base, engine, SessionLocal
from app.models import Employee
from app import schemas

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Salary Management API", version="1.0.0")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# CRUD Endpoints for Employee


@app.post("/employees", response_model=schemas.Employee, status_code=201)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    """Create a new employee"""
    db_employee = Employee(
        full_name=employee.full_name,
        job_title=employee.job_title,
        country=employee.country,
        salary=employee.salary,
    )
    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)
    return db_employee


@app.get("/employees", response_model=list[schemas.Employee])
def list_employees(db: Session = Depends(get_db)):
    """List all employees"""
    return db.query(Employee).all()


@app.get("/employees/{employee_id}", response_model=schemas.Employee)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    """Get an employee by ID"""
    db_employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return db_employee


@app.put("/employees/{employee_id}", response_model=schemas.Employee)
def update_employee(
    employee_id: int,
    employee_update: schemas.EmployeeUpdate,
    db: Session = Depends(get_db),
):
    """Update an employee"""
    db_employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    update_data = employee_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_employee, field, value)

    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)
    return db_employee


@app.delete("/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    """Delete an employee"""
    db_employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    db.delete(db_employee)
    db.commit()
    return None


# Salary Calculation Endpoint


def calculate_deductions(gross_salary: float, country: str) -> float:
    """Calculate deductions based on country"""
    if country == "India":
        return gross_salary * 0.10  # 10% TDS
    elif country == "United States":
        return gross_salary * 0.12  # 12% TDS
    else:
        return 0.0  # No deductions


@app.get(
    "/employees/{employee_id}/salary-calculation",
    response_model=schemas.SalaryCalculation,
)
def calculate_salary(employee_id: int, db: Session = Depends(get_db)):
    """Calculate net salary with deductions for an employee"""
    db_employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    gross_salary = db_employee.salary
    deductions = calculate_deductions(gross_salary, db_employee.country)
    net_salary = gross_salary - deductions

    return schemas.SalaryCalculation(
        gross_salary=gross_salary,
        deductions=deductions,
        net_salary=net_salary,
        country=db_employee.country,
    )


# Salary Metrics Endpoints


@app.get("/salary-metrics/country/{country}", response_model=schemas.SalaryMetrics)
def get_salary_metrics_by_country(country: str, db: Session = Depends(get_db)):
    """Get salary metrics (min, max, average) for a specific country"""
    metrics = (
        db.query(
            func.min(Employee.salary).label("min_salary"),
            func.max(Employee.salary).label("max_salary"),
            func.avg(Employee.salary).label("average_salary"),
        )
        .filter(Employee.country == country)
        .first()
    )

    if metrics[0] is None:  # No employees found in this country
        raise HTTPException(
            status_code=404, detail=f"No employees found in {country}"
        )

    return schemas.SalaryMetrics(
        country=country,
        min_salary=metrics[0],
        max_salary=metrics[1],
        average_salary=metrics[2],
    )


@app.get(
    "/salary-metrics/job-title/{job_title}",
    response_model=schemas.JobTitleMetrics,
)
def get_salary_metrics_by_job_title(job_title: str, db: Session = Depends(get_db)):
    """Get average salary for a specific job title"""
    average_salary = (
        db.query(func.avg(Employee.salary))
        .filter(Employee.job_title == job_title)
        .scalar()
    )

    if average_salary is None:  # No employees found with this job title
        raise HTTPException(
            status_code=404, detail=f"No employees found with job title: {job_title}"
        )

    return schemas.JobTitleMetrics(
        job_title=job_title,
        average_salary=average_salary,
    )


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok"}
