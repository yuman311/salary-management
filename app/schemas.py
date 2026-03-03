from pydantic import BaseModel, ConfigDict
from typing import Optional


class EmployeeBase(BaseModel):
    full_name: str
    job_title: str
    country: str
    salary: float


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    job_title: Optional[str] = None
    country: Optional[str] = None
    salary: Optional[float] = None


class Employee(EmployeeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class SalaryCalculation(BaseModel):
    gross_salary: float
    deductions: float
    net_salary: float
    country: str


class SalaryMetrics(BaseModel):
    country: str
    min_salary: float
    max_salary: float
    average_salary: float


class JobTitleMetrics(BaseModel):
    job_title: str
    average_salary: float
