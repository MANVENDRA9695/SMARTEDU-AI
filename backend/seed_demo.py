from datetime import date, timedelta

from app.database.database import SessionLocal, Base, engine
from app.core.security import hash_password
from app.models.models import (
    AcademicMark, Assessment, Attendance, ClassSession, CodingActivity, CodingProfile,
    StudentProfile, Subject, TeacherProfile, TeacherSubject, User,
    Exam, SyllabusUnit, SyllabusTopic, TopicAssessment,
)


Base.metadata.create_all(bind=engine)
db = SessionLocal()

def get_or_create_user(email, name, role, password):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(name=name, email=email, password_hash=hash_password(password), role=role)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


admin = get_or_create_user("admin@smartedu.demo", "Demo Administrator", "admin", "Admin@123")
teacher = get_or_create_user("teacher@smartedu.demo", "Demo Teacher", "teacher", "Teacher@123")
student = get_or_create_user("student@smartedu.demo", "Aarav Sharma", "student", "Student@123")

if not db.query(StudentProfile).filter(StudentProfile.user_id == student.id).first():
    profile = StudentProfile(
        user_id=student.id,
        enrollment_number="DEMO-2026-001",
        course="B.Tech Computer Science",
        semester=5,
        section="A",
        academic_year="2026-27",
    )
    db.add(profile)
    db.commit()
else:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student.id).first()

if not db.query(TeacherProfile).filter(TeacherProfile.user_id == teacher.id).first():
    db.add(TeacherProfile(user_id=teacher.id, employee_number="DEMO-T-001", department="Computer Science"))

if not db.query(CodingProfile).filter(CodingProfile.student_id == profile.id).first():
    db.add(CodingProfile(student_id=profile.id, github_username="demo-user", leetcode_username="", hackerrank_username=""))
db.commit()

teacher_profile = db.query(TeacherProfile).filter(TeacherProfile.user_id == teacher.id).first()

subjects = []
for code, name, semester in [
    ("CSE301", "Data Structures", 5),
    ("CSE302", "Database Systems", 5),
    ("CSE303", "Artificial Intelligence", 5),
]:
    subject = db.query(Subject).filter(Subject.code == code).first()
    if not subject:
        subject = Subject(name=name, code=code, semester=semester)
        db.add(subject)
        db.commit()
        db.refresh(subject)
    subjects.append(subject)

teacher_profile = db.query(TeacherProfile).filter(TeacherProfile.user_id == teacher.id).first()
for subject in subjects:
    assigned = db.query(TeacherSubject).filter(
        TeacherSubject.teacher_id == teacher_profile.id,
        TeacherSubject.subject_id == subject.id,
    ).first()
    if not assigned:
        db.add(TeacherSubject(teacher_id=teacher_profile.id, subject_id=subject.id))
db.commit()

if db.query(ClassSession).count() == 0:
    for index, subject in enumerate(subjects):
        for day in range(8):
            db.add(ClassSession(
                subject_id=subject.id,
                teacher_id=teacher_profile.id,
                session_date=date(2026, 11, 1 + index) + timedelta(days=day),
                topic=f"Demo lecture {day + 1}",
            ))
    db.commit()

for subject in subjects:
    sessions = db.query(ClassSession).filter(ClassSession.subject_id == subject.id).all()
    for session in sessions:
        existing = db.query(Attendance).filter(
            Attendance.student_id == profile.id,
            Attendance.session_id == session.id,
        ).first()
        if not existing:
            db.add(Attendance(
                student_id=profile.id,
                session_id=session.id,
                status="present" if session.id % 5 else "absent",
                remarks="DEMO DATA",
            ))
db.commit()

for index, subject in enumerate(subjects):
    assessment = db.query(Assessment).filter(
        Assessment.subject_id == subject.id,
        Assessment.title == "DEMO Midterm",
    ).first()
    if not assessment:
        assessment = Assessment(
            subject_id=subject.id,
            title="DEMO Midterm",
            assessment_type="Midterm",
            maximum_marks=100,
            assessment_date=date(2026, 10, 15 + index),
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
    mark = db.query(AcademicMark).filter(
        AcademicMark.student_id == profile.id,
        AcademicMark.assessment_id == assessment.id,
    ).first()
    if not mark:
        obtained = [78, 82, 68][index]
        percentage = obtained
        grade = "A" if percentage >= 80 else "B" if percentage >= 70 else "C"
        db.add(AcademicMark(
            student_id=profile.id,
            assessment_id=assessment.id,
            obtained_marks=obtained,
            grade=grade,
        ))
    db.commit()

    unit = db.query(SyllabusUnit).filter(
        SyllabusUnit.subject_id == subject.id,
        SyllabusUnit.title == f"DEMO {subject.name} Unit 1",
    ).first()
    if not unit:
        unit = SyllabusUnit(
            subject_id=subject.id,
            title=f"DEMO {subject.name} Unit 1",
            sequence_number=1,
        )
        db.add(unit)
        db.commit()
        db.refresh(unit)
    topic = db.query(SyllabusTopic).filter(
        SyllabusTopic.unit_id == unit.id,
        SyllabusTopic.title == f"DEMO {subject.name} Fundamentals",
    ).first()
    if not topic:
        topic = SyllabusTopic(
            unit_id=unit.id,
            title=f"DEMO {subject.name} Fundamentals",
            subtopic="Core concepts",
            difficulty="medium",
        )
        db.add(topic)
        db.commit()
        db.refresh(topic)
    mapping = db.query(TopicAssessment).filter(
        TopicAssessment.topic_id == topic.id,
        TopicAssessment.assessment_id == assessment.id,
    ).first()
    if not mapping:
        db.add(TopicAssessment(topic_id=topic.id, assessment_id=assessment.id))
        db.commit()

    exam = db.query(Exam).filter(
        Exam.subject_id == subject.id,
        Exam.title == f"DEMO {subject.name} Exam",
    ).first()
    if not exam:
        db.add(Exam(
            subject_id=subject.id,
            title=f"DEMO {subject.name} Exam",
            exam_date=date(2026, 12, 15 + index),
            maximum_marks=100,
            description="DEMO DATA - scheduled academic exam",
        ))
        db.commit()

if db.query(CodingActivity).filter(CodingActivity.student_id == profile.id).count() == 0:
    for day in range(1, 7):
        db.add(CodingActivity(
            student_id=profile.id,
            platform="GitHub",
            activity_date=date(2026, 11, day),
            problems_solved=day * 2,
            submissions=day * 3,
            source="manual",
        ))
db.commit()
db.close()
print("SMARTEDU-AI demo data created.")
