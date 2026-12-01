# SMARTEDU-AI Software Requirements Specification

## Project Information

- Project Name: SmartEdu-AI
- Developer: Manvendra Singh Tomar
- Course: B.Tech Computer Science and Engineering

## 1. Project Overview

SMARTEDU-AI ek web-based academic monitoring system hai jo student attendance, assessment marks, coding activity, aur syllabus progress ko ek central portal par organize karta hai.

## 2. Problem Statement

Student ki progress information attendance register, marksheets, aur coding platforms me alag-alag hoti hai. SMARTEDU-AI authorized role-based access ke through ye data ek saath dikhata hai aur explainable study insights generate karta hai.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | Users must register and log in securely. |
| FR-02 | The system must enforce Student, Teacher, and Admin roles. |
| FR-03 | Admin users must manage subjects and system information. |
| FR-04 | Teachers must create sessions and mark authorized attendance. |
| FR-05 | The system must prevent duplicate student/session attendance. |
| FR-06 | The system must calculate attendance as attended classes divided by conducted classes. |
| FR-07 | Students must only view their own private dashboard and records. |
| FR-08 | Teachers must enter marks for valid assessments and students. |
| FR-09 | Obtained marks must not exceed maximum marks. |
| FR-10 | Coding activity must support manual, imported, and API source labels. |
| FR-11 | Insights must explain attendance, academic, and coding findings. |
| FR-12 | Reports must export actual database values as CSV. |

## Non-Functional Requirements

- Responsive web interface
- Passwords never stored as plain text
- JWT authentication
- Pydantic request validation
- SQLAlchemy ORM database access
- SQLite for local development and PostgreSQL in Docker
- Swagger API documentation
- Docker support
- No external paid service required for local use

## Limitations

- The first analysis engine uses documented rules, not a trained ML model.
- Coding platform API synchronization is not enabled.
- Demo records are fictional.
- AWS deployment is not claimed or executed.
