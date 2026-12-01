# SMARTEDU-AI Database Design

## Core Entities

| Table | Purpose |
|---|---|
| users | Authentication identity, role, active status |
| student_profiles | Student academic profile |
| teacher_profiles | Teacher identity and department |
| classes | Course, semester, section, and academic year |
| enrollments | Student-class relationship |
| subjects | Subjects offered |
| teacher_subjects | Teacher authorization for subjects |
| class_sessions | Conducted classes and dates |
| attendance | Student status for a class session |
| assessments | Assessment metadata and maximum marks |
| academic_marks | Student marks for assessments |
| exams | Subject exam dates and maximum marks |
| exam_results | Student exam marks |
| syllabus_units | Subject-level syllabus units |
| syllabus_topics | Unit topics and subtopics |
| topic_assessments | Mapping between topics and assessments |
| coding_profiles | Coding platform usernames |
| coding_activity | Student coding activity with source metadata |
| predictions | Recorded performance predictions |
| risk_assessments | Rule or model risk results |
| recommendations | Personalized study recommendations |
| study_plan_items | Date-based study plan |
| performance_analysis | Stored explainable analysis summaries |
| audit_logs | Administrative change audit records |

## Important Constraints

- User email is unique.
- Student enrollment number is unique.
- One student can have one user profile.
- One teacher can have one teacher profile.
- Student attendance is unique by student and class session.
- Student assessment marks are unique by student and assessment.
- Student exam marks are unique by student and exam.
- Teacher-subject assignments are unique.
- Student-class enrollments are unique.
- Class identities prevent duplicate class records.

## Relationship Summary

```mermaid
erDiagram
  USERS ||--o| STUDENT_PROFILES : has
  USERS ||--o| TEACHER_PROFILES : has
  STUDENT_PROFILES ||--o{ ENROLLMENTS : joins
  CLASSES ||--o{ ENROLLMENTS : contains
  TEACHERS ||--o{ TEACHER_SUBJECTS : assigned
  SUBJECTS ||--o{ TEACHER_SUBJECTS : includes
  SUBJECTS ||--o{ CLASS_SESSIONS : schedules
  CLASS_SESSIONS ||--o{ ATTENDANCE : records
  STUDENT_PROFILES ||--o{ ATTENDANCE : has
  SUBJECTS ||--o{ ASSESSMENTS : contains
  ASSESSMENTS ||--o{ ACADEMIC_MARKS : scored
  SUBJECTS ||--o{ EXAMS : schedules
  EXAMS ||--o{ EXAM_RESULTS : scores
  SUBJECTS ||--o{ SYLLABUS_UNITS : organizes
  SYLLABUS_UNITS ||--o{ SYLLABUS_TOPICS : contains
  SYLLABUS_TOPICS ||--o{ TOPIC_ASSESSMENTS : mapped
  STUDENT_PROFILES ||--o{ PREDICTIONS : receives
  STUDENT_PROFILES ||--o{ RISK_ASSESSMENTS : receives
  STUDENT_PROFILES ||--o{ RECOMMENDATIONS : receives
  STUDENT_PROFILES ||--o{ STUDY_PLAN_ITEMS : receives
```
