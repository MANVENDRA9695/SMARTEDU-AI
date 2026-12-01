# SMARTEDU-AI Architecture

```text
Browser / Plain HTML-CSS-JavaScript
             |
             | REST API + JWT
             v
FastAPI Backend
  |-- Authentication and RBAC
  |-- Student, attendance, academic, coding APIs
  |-- Explainable rule-based analysis service
  |-- CSV report service
             |
             v
SQLite locally / Render managed PostgreSQL in public deployment
```

## Database Relationships

- One User can have one StudentProfile or TeacherProfile.
- A Subject has many ClassSessions and Assessments.
- A TeacherProfile has many TeacherSubject assignments.
- A StudentProfile has many Attendance, AcademicMark, CodingActivity, and PerformanceAnalysis records.
- Each Student and ClassSession pair has at most one Attendance record.
- Each Student and Assessment pair has at most one AcademicMark record.

## Analysis Formula

The initial overall score is:

`Attendance × 0.35 + Academic Percentage × 0.45 + min(Coding Problems, 100) × 0.20`

This formula is transparent and documented. It is not presented as a trained predictive ML model.
