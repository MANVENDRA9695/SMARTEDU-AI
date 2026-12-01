from datetime import date
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern="^(student|teacher|admin)$")


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=180)
    password: str


class StudentCreate(BaseModel):
    user_id: int
    enrollment_number: str = Field(min_length=1, max_length=50)
    course: str = Field(min_length=1, max_length=100)
    semester: int = Field(ge=1, le=12)
    section: str = Field(min_length=1, max_length=20)
    academic_year: str = Field(min_length=4, max_length=20)


class SubjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=1, max_length=30)
    semester: int = Field(ge=1, le=12)


class SessionCreate(BaseModel):
    subject_id: int
    teacher_id: int
    session_date: date
    topic: str = Field(default="", max_length=200)


class AttendanceCreate(BaseModel):
    student_id: int
    session_id: int
    status: str = Field(pattern="^(present|absent)$")
    remarks: str = Field(default="", max_length=500)


class AssessmentCreate(BaseModel):
    subject_id: int
    title: str = Field(min_length=1, max_length=160)
    assessment_type: str = Field(min_length=1, max_length=30)
    maximum_marks: float = Field(gt=0)
    assessment_date: date


class MarkCreate(BaseModel):
    student_id: int
    assessment_id: int
    obtained_marks: float = Field(ge=0)


class CodingActivityCreate(BaseModel):
    student_id: int
    platform: str = Field(min_length=2, max_length=40)
    activity_date: date
    problems_solved: int = Field(ge=0)
    submissions: int = Field(ge=0)
    source: str = Field(default="manual", pattern="^(manual|imported|api)$")


class AdminUserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern="^(student|teacher|admin)$")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AttendanceProjectionRequest(BaseModel):
    student_id: int
    subject_id: int
    upcoming_lectures: int = Field(ge=0, le=365)
    required_percent: float = Field(default=75, gt=0, le=100)


class ExamCreate(BaseModel):
    subject_id: int
    title: str = Field(min_length=2, max_length=160)
    exam_date: date
    maximum_marks: float = Field(gt=0)
    description: str = Field(default="", max_length=1000)


class ExamResultCreate(BaseModel):
    student_id: int
    exam_id: int
    obtained_marks: float = Field(ge=0)


class SyllabusUnitCreate(BaseModel):
    subject_id: int
    title: str = Field(min_length=2, max_length=160)
    sequence_number: int = Field(default=1, ge=1)


class SyllabusTopicCreate(BaseModel):
    unit_id: int
    title: str = Field(min_length=2, max_length=160)
    subtopic: str = Field(default="", max_length=160)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")


class TopicAssessmentCreate(BaseModel):
    topic_id: int
    assessment_id: int


class WhatIfRequest(BaseModel):
    student_id: int
    next_assessment_score: float | None = Field(default=None, ge=0, le=100)
    remaining_attendance_percent: float | None = Field(default=None, ge=0, le=100)
    weak_topic_study_hours: float | None = Field(default=None, ge=0, le=200)
