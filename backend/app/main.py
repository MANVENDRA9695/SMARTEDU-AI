from datetime import date, datetime, timezone
from io import StringIO
import csv
from pathlib import Path
import jwt

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, get_current_user, hash_password, require_roles, verify_password
from app.database.database import Base, engine, get_db
from app.models.models import (
    AcademicMark, Assessment, Attendance, ClassSession, CodingActivity, CodingProfile,
    AuditLog, PerformanceAnalysis, RevokedToken, StudentProfile, Subject, TeacherProfile, TeacherSubject, User,
    Exam, ExamResult, SyllabusUnit, SyllabusTopic, TopicAssessment, RiskAssessment,
    Recommendation, StudyPlanItem,
)
from app.schemas.schemas import (
    AssessmentCreate, AttendanceCreate, CodingActivityCreate, LoginRequest, MarkCreate,
    RegisterRequest, SessionCreate, StudentCreate, SubjectCreate, AdminUserCreate,
    PasswordChangeRequest,
    AttendanceProjectionRequest, ExamCreate, ExamResultCreate, SyllabusUnitCreate,
    SyllabusTopicCreate, TopicAssessmentCreate, WhatIfRequest,
)
from app.services.analysis import academic_percentage, analyze_student, attendance_percentage
from app.services.analysis import project_attendance, risk_assessment, weak_topic_status, what_if


Base.metadata.create_all(bind=engine)
app = FastAPI(title=settings.app_name, version="1.0.0")
cors_origins = ["*"] if settings.cors_origins.strip() == "*" else [
    origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def log_error(db: Session, status: int, detail: str):
    raise HTTPException(status_code=status, detail=detail)


def add_audit(db: Session, actor: User | None, action: str, entity_type: str,
              entity_id: int | None = None, details: str = ""):
    db.add(AuditLog(actor_user_id=actor.id if actor else None,
                    action=action, entity_type=entity_type, entity_id=entity_id, details=details))


@app.get("/api/health")
def health():
    return {"status": "healthy", "database": "connected", "app": settings.app_name}


@app.post("/api/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if payload.role != "student":
        raise HTTPException(status_code=403, detail="Public registration is allowed only for students")
    if db.query(User).filter(func.lower(User.email) == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(name=payload.name, email=str(payload.email).lower(), password_hash=hash_password(payload.password), role=payload.role)
    db.add(user)
    db.flush()
    if payload.role == "student":
        db.add(StudentProfile(user_id=user.id, enrollment_number=f"PENDING-{user.id}", course="Pending", semester=1, section="A", academic_year="2026-27"))
        db.add(CodingProfile(student_id=user.id))
    elif payload.role == "teacher":
        db.add(TeacherProfile(user_id=user.id, employee_number=f"PENDING-{user.id}", department="General"))
    add_audit(db, user, "register", "user", user.id, f"Public student registration for {user.email}")
    db.commit()
    db.refresh(user)
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == str(payload.email).lower()).first()
    if not user:
        profile = db.query(StudentProfile).filter(
            func.lower(StudentProfile.enrollment_number) == str(payload.email).lower()
        ).first()
        if profile:
            user = db.get(User, profile.user_id)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    add_audit(db, user, "login", "user", user.id, "Successful JWT login")
    db.commit()
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role}}


@app.post("/api/auth/logout")
def logout(authorization: str = Header(default=""), db: Session = Depends(get_db),
           user: User = Depends(get_current_user)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        token_id = payload["jti"]
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid access token")
    if not db.query(RevokedToken).filter(RevokedToken.token_id == token_id).first():
        db.add(RevokedToken(token_id=token_id, expires_at=expires_at))
    add_audit(db, user, "logout", "user", user.id, "JWT access token revoked")
    db.commit()
    return {"logged_out": True}


@app.post("/api/auth/change-password")
def change_password(payload: PasswordChangeRequest, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=400, detail="New password must differ from the current password")
    user.password_hash = hash_password(payload.new_password)
    add_audit(db, user, "password_change", "user", user.id, "Password changed successfully")
    db.commit()
    return {"password_changed": True}


@app.get("/api/auth/me")
def current_user(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = None
    if user.role == "student":
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    elif user.role == "teacher":
        profile = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role,
            "profile_id": profile.id if profile else None}


@app.post("/api/admin/users")
def admin_create_user(payload: AdminUserCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    if db.query(User).filter(func.lower(User.email) == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    account = User(name=payload.name, email=str(payload.email).lower(),
                   password_hash=hash_password(payload.password), role=payload.role)
    db.add(account)
    db.flush()
    if payload.role == "student":
        profile = StudentProfile(user_id=account.id, enrollment_number=f"PENDING-{account.id}",
                                 course="Pending", semester=1, section="A", academic_year="2026-27")
        db.add(profile)
        db.flush()
        db.add(CodingProfile(student_id=profile.id))
    elif payload.role == "teacher":
        db.add(TeacherProfile(user_id=account.id, employee_number=f"PENDING-{account.id}",
                              department="General"))
    db.commit()
    db.refresh(account)
    add_audit(db, user, "create_user", "user", account.id, f"Created {account.role} account")
    db.commit()
    return {"id": account.id, "name": account.name, "email": account.email,
            "role": account.role, "is_active": account.is_active}


@app.get("/api/admin/users")
def admin_list_users(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    rows = db.query(User).order_by(User.id).all()
    return [{"id": row.id, "name": row.name, "email": row.email,
             "role": row.role, "is_active": row.is_active} for row in rows]


@app.patch("/api/admin/users/{user_id}/status")
def set_user_status(user_id: int, is_active: bool = Query(...), db: Session = Depends(get_db),
                    user: User = Depends(require_roles("admin"))):
    account = db.get(User, user_id)
    if not account:
        raise HTTPException(status_code=404, detail="User not found")
    if account.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own account")
    account.is_active = is_active
    add_audit(db, user, "update_user_status", "user", account.id,
              f"Set is_active={is_active}")
    db.commit()
    return {"id": account.id, "is_active": account.is_active}


@app.get("/api/students")
def list_students(db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    query = db.query(StudentProfile, User).join(User, StudentProfile.user_id == User.id)
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        if not own:
            rows = []
        else:
            subject_ids = [row.subject_id for row in db.query(TeacherSubject).filter(
                TeacherSubject.teacher_id == own.id).all()]
            session_ids = [row.id for row in db.query(ClassSession).filter(
                ClassSession.teacher_id == own.id).all()]
            assessment_ids = [row.id for row in db.query(Assessment).filter(
                Assessment.subject_id.in_(subject_ids)).all()] if subject_ids else []
            student_ids = set(
                row.student_id for row in db.query(Attendance).filter(
                    Attendance.session_id.in_(session_ids)).all()
            ) if session_ids else set()
            student_ids.update(
                row.student_id for row in db.query(AcademicMark).filter(
                    AcademicMark.assessment_id.in_(assessment_ids)).all()
            ) if assessment_ids else None
            query = query.filter(StudentProfile.id.in_(student_ids)) if student_ids else query.filter(False)
            rows = query.all()
    else:
        rows = query.all()
    return [{"id": profile.id, "name": account.name, "email": account.email,
             "enrollment_number": profile.enrollment_number, "course": profile.course,
             "semester": profile.semester, "section": profile.section,
             "academic_year": profile.academic_year} for profile, account in rows]


@app.post("/api/students")
def create_student(payload: StudentCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    account = db.get(User, payload.user_id)
    if not account or account.role != "student":
        raise HTTPException(status_code=400, detail="Valid student user required")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == payload.user_id).first()
    if not profile:
        profile = StudentProfile(user_id=payload.user_id)
        db.add(profile)
    if db.query(StudentProfile).filter(StudentProfile.enrollment_number == payload.enrollment_number, StudentProfile.id != profile.id).first():
        raise HTTPException(status_code=409, detail="Enrollment number already exists")
    profile.enrollment_number = payload.enrollment_number
    profile.course = payload.course
    profile.semester = payload.semester
    profile.section = payload.section
    profile.academic_year = payload.academic_year
    db.commit()
    db.refresh(profile)
    return {"id": profile.id, "enrollment_number": profile.enrollment_number}


@app.get("/api/students/{student_id}")
def get_student(student_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own_profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own_profile or own_profile.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot access another student's profile")
    account = db.get(User, profile.user_id)
    return {"id": profile.id, "name": account.name, "email": account.email,
            "enrollment_number": profile.enrollment_number, "course": profile.course,
            "semester": profile.semester, "section": profile.section, "academic_year": profile.academic_year}


@app.get("/api/subjects")
def subjects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Subject).order_by(Subject.name).all()
    return [{"id": row.id, "name": row.name, "code": row.code, "semester": row.semester} for row in rows]


@app.post("/api/subjects")
def create_subject(payload: SubjectCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    if db.query(Subject).filter(func.lower(Subject.code) == payload.code.lower()).first():
        raise HTTPException(status_code=409, detail="Subject code already exists")
    subject = Subject(name=payload.name, code=payload.code.upper(), semester=payload.semester)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return {"id": subject.id, "name": subject.name, "code": subject.code, "semester": subject.semester}


@app.post("/api/attendance/sessions")
def create_session(payload: SessionCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(Subject, payload.subject_id) or not db.get(TeacherProfile, payload.teacher_id):
        raise HTTPException(status_code=400, detail="Valid subject and teacher required")
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        if not own or own.id != payload.teacher_id:
            raise HTTPException(status_code=403, detail="Cannot create a class session for another teacher")
        assigned = db.query(TeacherSubject).filter(
            TeacherSubject.teacher_id == own.id,
            TeacherSubject.subject_id == payload.subject_id,
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="Subject is not assigned to this teacher")
    session = ClassSession(**payload.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"id": session.id, "subject_id": session.subject_id, "teacher_id": session.teacher_id,
            "session_date": session.session_date.isoformat(), "topic": session.topic}


@app.get("/api/attendance/sessions")
def list_sessions(db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    query = db.query(ClassSession)
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        query = query.filter(ClassSession.teacher_id == own.id) if own else query.filter(False)
    rows = query.order_by(ClassSession.session_date.desc()).all()
    return [{"id": row.id, "subject_id": row.subject_id, "teacher_id": row.teacher_id,
             "session_date": row.session_date.isoformat(), "topic": row.topic} for row in rows]


@app.post("/api/attendance")
def mark_attendance(payload: AttendanceCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(StudentProfile, payload.student_id):
        raise HTTPException(status_code=400, detail="Student not found")
    session = db.get(ClassSession, payload.session_id)
    if not session:
        raise HTTPException(status_code=400, detail="Class session not found")
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        if not own or own.id != session.teacher_id:
            raise HTTPException(status_code=403, detail="Cannot mark attendance for another teacher's class")
    existing = db.query(Attendance).filter(Attendance.student_id == payload.student_id, Attendance.session_id == payload.session_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Attendance already recorded for this student and session")
    record = Attendance(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "student_id": record.student_id, "session_id": record.session_id, "status": record.status}


@app.get("/api/attendance/{student_id}")
def student_attendance(student_id: int, subject_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot view another student's attendance")
    query = db.query(Attendance, ClassSession, Subject).join(
        ClassSession, Attendance.session_id == ClassSession.id
    ).join(Subject, ClassSession.subject_id == Subject.id).filter(Attendance.student_id == student_id)
    if subject_id:
        query = query.filter(Subject.id == subject_id)
    rows = query.order_by(ClassSession.session_date.desc()).all()
    return {
        "percentage": attendance_percentage(db, student_id, subject_id),
        "warning": attendance_percentage(db, student_id, subject_id) < settings.attendance_warning_threshold,
        "history": [{"session_id": session.id, "subject": subject.name, "date": session.session_date.isoformat(),
                     "status": record.status} for record, session, subject in rows],
    }


@app.post("/api/assessments")
def create_assessment(payload: AssessmentCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(Subject, payload.subject_id):
        raise HTTPException(status_code=400, detail="Subject not found")
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        assigned = db.query(TeacherSubject).filter(
            TeacherSubject.teacher_id == own.id if own else TeacherSubject.id == -1,
            TeacherSubject.subject_id == payload.subject_id,
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="Subject is not assigned to this teacher")
    assessment = Assessment(**payload.model_dump())
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return {"id": assessment.id, "title": assessment.title, "maximum_marks": assessment.maximum_marks}


@app.get("/api/assessments")
def list_assessments(db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    query = db.query(Assessment)
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        subject_ids = [row.subject_id for row in db.query(TeacherSubject).filter(
            TeacherSubject.teacher_id == own.id).all()] if own else []
        query = query.filter(Assessment.subject_id.in_(subject_ids)) if subject_ids else query.filter(False)
    rows = query.order_by(Assessment.assessment_date.desc()).all()
    return [{"id": row.id, "subject_id": row.subject_id, "title": row.title,
             "assessment_type": row.assessment_type, "maximum_marks": row.maximum_marks,
             "assessment_date": row.assessment_date.isoformat()} for row in rows]


@app.post("/api/academic/marks")
def enter_marks(payload: MarkCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    student = db.get(StudentProfile, payload.student_id)
    assessment = db.get(Assessment, payload.assessment_id)
    if not student or not assessment:
        raise HTTPException(status_code=400, detail="Valid student and assessment required")
    if payload.obtained_marks > assessment.maximum_marks:
        raise HTTPException(status_code=400, detail="Obtained marks cannot exceed maximum marks")
    if user.role == "teacher":
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        assigned = db.query(TeacherSubject).filter(
            TeacherSubject.teacher_id == own.id if own else TeacherSubject.id == -1,
            TeacherSubject.subject_id == assessment.subject_id,
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="Cannot enter marks for an unassigned subject")
    existing = db.query(AcademicMark).filter(AcademicMark.student_id == payload.student_id,
                                               AcademicMark.assessment_id == payload.assessment_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Marks already recorded for this assessment")
    percentage = payload.obtained_marks / assessment.maximum_marks * 100
    grade = "A+" if percentage >= 90 else "A" if percentage >= 80 else "B" if percentage >= 70 else "C" if percentage >= 60 else "D" if percentage >= 50 else "F"
    mark = AcademicMark(**payload.model_dump(), grade=grade)
    db.add(mark)
    db.commit()
    db.refresh(mark)
    return {"id": mark.id, "obtained_marks": mark.obtained_marks, "maximum_marks": assessment.maximum_marks,
            "percentage": round(percentage, 2), "grade": grade}


@app.get("/api/academic/{student_id}")
def academic_progress(student_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot view another student's marks")
    rows = db.query(AcademicMark, Assessment, Subject).join(
        Assessment, AcademicMark.assessment_id == Assessment.id
    ).join(Subject, Assessment.subject_id == Subject.id).filter(AcademicMark.student_id == student_id).all()
    average, trend = academic_percentage(db, student_id)
    return {"average_percentage": average, "trend": trend,
            "history": [{"title": assessment.title, "subject": subject.name,
                         "obtained_marks": mark.obtained_marks, "maximum_marks": assessment.maximum_marks,
                         "grade": mark.grade, "date": assessment.assessment_date.isoformat()}
                        for mark, assessment, subject in rows]}


@app.post("/api/coding/activity")
def add_coding(payload: CodingActivityCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, payload.student_id)
    if not profile:
        raise HTTPException(status_code=400, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != payload.student_id:
            raise HTTPException(status_code=403, detail="Cannot add another student's coding activity")
    activity = CodingActivity(**payload.model_dump())
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return {"id": activity.id, "platform": activity.platform, "problems_solved": activity.problems_solved,
            "source": activity.source}


@app.get("/api/coding/{student_id}")
def coding_progress(student_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot view another student's coding activity")
    rows = db.query(CodingActivity).filter(CodingActivity.student_id == student_id).order_by(CodingActivity.activity_date.desc()).all()
    return {"total_problems_solved": sum(row.problems_solved for row in rows),
            "total_submissions": sum(row.submissions for row in rows),
            "history": [{"platform": row.platform, "date": row.activity_date.isoformat(),
                         "problems_solved": row.problems_solved, "submissions": row.submissions,
                         "source": row.source} for row in rows]}


@app.post("/api/insights/{student_id}")
def generate_insights(student_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot analyze another student's data")
    result = analyze_student(db, student_id)
    record = PerformanceAnalysis(
        student_id=student_id,
        overall_score=result["overall_score"],
        summary=f"Overall rule-based score: {result['overall_score']}",
        strengths="; ".join(result["strengths"]),
        improvements="; ".join(result["improvement_areas"]),
        suggestions="; ".join(result["suggestions"]),
    )
    db.add(record)
    db.commit()
    return result


@app.get("/api/dashboards/student/{student_id}")
def student_dashboard(student_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot view another student's dashboard")
    account = db.get(User, profile.user_id)
    insights = analyze_student(db, student_id)
    coding = sum(row.problems_solved for row in db.query(CodingActivity).filter(CodingActivity.student_id == student_id).all())
    return {"profile": {"name": account.name, "email": account.email, "enrollment_number": profile.enrollment_number,
                        "course": profile.course, "semester": profile.semester, "section": profile.section},
            "attendance_percentage": insights["attendance_percentage"],
            "academic_percentage": insights["academic_percentage"],
            "coding_problems_solved": coding,
            "overall_score": insights["overall_score"],
            "academic_trend": insights["academic_trend"],
            "strengths": insights["strengths"],
            "improvement_areas": insights["improvement_areas"],
            "suggestions": insights["suggestions"]}


@app.get("/api/dashboards/teacher")
def teacher_dashboard(db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "teacher"))):
    if user.role == "admin":
        subjects_count = db.query(func.count(Subject.id)).scalar() or 0
        student_count = db.query(func.count(StudentProfile.id)).scalar() or 0
        session_count = db.query(func.count(ClassSession.id)).scalar() or 0
    else:
        own = db.query(TeacherProfile).filter(TeacherProfile.user_id == user.id).first()
        if not own:
            return {"subjects": 0, "students": 0, "class_sessions": 0}
        assignments = db.query(TeacherSubject).filter(TeacherSubject.teacher_id == own.id).all()
        subject_ids = [row.subject_id for row in assignments]
        subjects_count = len(subject_ids)
        sessions = db.query(ClassSession).filter(ClassSession.teacher_id == own.id).all()
        session_ids = [row.id for row in sessions]
        student_ids = {row.student_id for row in db.query(Attendance).filter(
            Attendance.session_id.in_(session_ids)).all()} if session_ids else set()
        student_count = len(student_ids)
        session_count = len(sessions)
    return {"subjects": subjects_count, "students": student_count, "class_sessions": session_count}


@app.get("/api/dashboards/admin")
def admin_dashboard(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return {
        "users": db.query(func.count(User.id)).scalar() or 0,
        "students": db.query(func.count(StudentProfile.id)).scalar() or 0,
        "teachers": db.query(func.count(TeacherProfile.id)).scalar() or 0,
        "subjects": db.query(func.count(Subject.id)).scalar() or 0,
        "assessments": db.query(func.count(Assessment.id)).scalar() or 0,
    }


@app.get("/api/reports/performance/{student_id}/csv")
def performance_csv(student_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = db.get(StudentProfile, student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot export another student's report")
    account = db.get(User, profile.user_id)
    result = analyze_student(db, student_id)
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["name", "enrollment_number", "attendance_percentage", "academic_percentage",
                     "coding_problems_solved", "overall_score", "method"])
    writer.writerow([account.name, profile.enrollment_number, result["attendance_percentage"],
                     result["academic_percentage"], result["coding_problems_solved"],
                     result["overall_score"], result["method"]])
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f"attachment; filename=smartedu_{student_id}_report.csv"})


@app.post("/api/attendance/project")
def attendance_project(payload: AttendanceProjectionRequest, db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    student = db.get(StudentProfile, payload.student_id)
    subject = db.get(Subject, payload.subject_id)
    if not student or not subject:
        raise HTTPException(status_code=404, detail="Student or subject not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != payload.student_id:
            raise HTTPException(status_code=403, detail="Cannot access another student's attendance")
    sessions = db.query(ClassSession).filter(ClassSession.subject_id == payload.subject_id).all()
    conducted = len(sessions)
    session_ids = [session.id for session in sessions]
    attended = db.query(Attendance).filter(
        Attendance.student_id == payload.student_id,
        Attendance.status == "present",
        Attendance.session_id.in_(session_ids),
    ).count() if session_ids else 0
    return project_attendance(attended, conducted, payload.upcoming_lectures,
                              payload.required_percent)


@app.post("/api/exams")
def create_exam(payload: ExamCreate, db: Session = Depends(get_db),
                user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(Subject, payload.subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    exam = Exam(**payload.model_dump())
    db.add(exam)
    db.commit()
    db.refresh(exam)
    add_audit(db, user, "create_exam", "exam", exam.id, exam.title)
    db.commit()
    return {"id": exam.id, "subject_id": exam.subject_id, "title": exam.title,
            "exam_date": exam.exam_date.isoformat(), "maximum_marks": exam.maximum_marks}


@app.get("/api/exams")
def list_exams(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Exam).order_by(Exam.exam_date).all()
    return [{"id": row.id, "subject_id": row.subject_id, "title": row.title,
             "exam_date": row.exam_date.isoformat(), "maximum_marks": row.maximum_marks,
             "description": row.description} for row in rows]


@app.post("/api/exams/results")
def create_exam_result(payload: ExamResultCreate, db: Session = Depends(get_db),
                       user: User = Depends(require_roles("admin", "teacher"))):
    student = db.get(StudentProfile, payload.student_id)
    exam = db.get(Exam, payload.exam_id)
    if not student or not exam:
        raise HTTPException(status_code=404, detail="Student or exam not found")
    if payload.obtained_marks > exam.maximum_marks:
        raise HTTPException(status_code=400, detail="Obtained marks cannot exceed exam maximum marks")
    existing = db.query(ExamResult).filter(
        ExamResult.student_id == payload.student_id,
        ExamResult.exam_id == payload.exam_id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Exam result already recorded")
    percentage = payload.obtained_marks / exam.maximum_marks * 100
    grade = "A+" if percentage >= 90 else "A" if percentage >= 80 else "B" if percentage >= 70 else "C" if percentage >= 60 else "D" if percentage >= 50 else "F"
    result = ExamResult(student_id=payload.student_id, exam_id=payload.exam_id,
                        obtained_marks=payload.obtained_marks, grade=grade)
    db.add(result)
    db.commit()
    db.refresh(result)
    return {"id": result.id, "obtained_marks": result.obtained_marks,
            "maximum_marks": exam.maximum_marks, "percentage": round(percentage, 2),
            "grade": grade}


@app.post("/api/syllabus/units")
def create_syllabus_unit(payload: SyllabusUnitCreate, db: Session = Depends(get_db),
                         user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(Subject, payload.subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    unit = SyllabusUnit(**payload.model_dump())
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return {"id": unit.id, "subject_id": unit.subject_id, "title": unit.title,
            "sequence_number": unit.sequence_number}


@app.post("/api/syllabus/topics")
def create_syllabus_topic(payload: SyllabusTopicCreate, db: Session = Depends(get_db),
                          user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(SyllabusUnit, payload.unit_id):
        raise HTTPException(status_code=404, detail="Syllabus unit not found")
    topic = SyllabusTopic(**payload.model_dump())
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return {"id": topic.id, "unit_id": topic.unit_id, "title": topic.title,
            "subtopic": topic.subtopic, "difficulty": topic.difficulty}


@app.post("/api/syllabus/topic-assessments")
def map_topic_assessment(payload: TopicAssessmentCreate, db: Session = Depends(get_db),
                         user: User = Depends(require_roles("admin", "teacher"))):
    if not db.get(SyllabusTopic, payload.topic_id) or not db.get(Assessment, payload.assessment_id):
        raise HTTPException(status_code=404, detail="Topic or assessment not found")
    existing = db.query(TopicAssessment).filter(
        TopicAssessment.topic_id == payload.topic_id,
        TopicAssessment.assessment_id == payload.assessment_id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Topic-assessment mapping already exists")
    mapping = TopicAssessment(**payload.model_dump())
    db.add(mapping)
    db.commit()
    db.refresh(mapping)
    return {"id": mapping.id, "topic_id": mapping.topic_id,
            "assessment_id": mapping.assessment_id}


@app.get("/api/syllabus/topics")
def list_syllabus_topics(subject_id: int | None = None, db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    query = db.query(SyllabusTopic, SyllabusUnit).join(
        SyllabusUnit, SyllabusTopic.unit_id == SyllabusUnit.id)
    if subject_id:
        query = query.filter(SyllabusUnit.subject_id == subject_id)
    rows = query.order_by(SyllabusUnit.sequence_number, SyllabusTopic.id).all()
    return [{"id": topic.id, "unit_id": topic.unit_id, "subject_id": unit.subject_id,
             "title": topic.title, "subtopic": topic.subtopic,
             "difficulty": topic.difficulty} for topic, unit in rows]


@app.post("/api/analysis/risk/{student_id}")
def generate_risk(student_id: int, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot analyze another student's data")
    result = risk_assessment(db, student_id)
    record = RiskAssessment(student_id=student_id, risk_level=result["risk_level"],
                            reasons="; ".join(result["reasons"]))
    db.add(record)
    db.commit()
    return result


@app.get("/api/analysis/weak-topics/{student_id}")
def weak_topics(student_id: int, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot analyze another student's data")
    return weak_topic_status(db, student_id)


@app.post("/api/analysis/recommendations/{student_id}")
def recommendations(student_id: int, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    student = db.get(StudentProfile, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != student_id:
            raise HTTPException(status_code=403, detail="Cannot analyze another student's data")
    weak = weak_topic_status(db, student_id)
    risk = risk_assessment(db, student_id)
    items = []
    if weak["weak_topics"]:
        for weak_topic in weak["weak_topics"][:3]:
            item = Recommendation(
                student_id=student_id,
                subject="Mapped subject",
                topic=weak_topic["topic"],
                reason=f"Mapped assessment percentage was {weak_topic['assessment_percentage']}%",
                study_duration_minutes=90,
                study_method="Review notes, solve 10 practice questions, and retest the topic.",
            )
            db.add(item)
            items.append({"topic": item.topic, "duration_minutes": item.study_duration_minutes,
                          "method": item.study_method, "reason": item.reason})
    elif risk["risk_level"] != "Low":
        item = Recommendation(
            student_id=student_id,
            subject="General",
            topic="Lowest priority academic area",
            reason="; ".join(risk["reasons"]),
            study_duration_minutes=60,
            study_method="Revise weak subjects and consult the teacher for a topic-level plan.",
        )
        db.add(item)
        items.append({"topic": item.topic, "duration_minutes": item.study_duration_minutes,
                      "method": item.study_method, "reason": item.reason})
    else:
        items.append({"topic": "Maintain current progress", "duration_minutes": 45,
                      "method": "Continue regular revision and practice.",
                      "reason": "Current rule-based risk level is Low."})
    db.commit()
    return {"recommendations": items,
            "method": "Rule-based recommendations from available mapped and attendance data"}


@app.post("/api/analysis/what-if")
def what_if_simulation(payload: WhatIfRequest, db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    student = db.get(StudentProfile, payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != payload.student_id:
            raise HTTPException(status_code=403, detail="Cannot simulate another student's data")
    return what_if(db, payload.student_id, payload.next_assessment_score,
                   payload.remaining_attendance_percent, payload.weak_topic_study_hours)


@app.post("/api/assistant/coach")
def ai_coach(payload: dict, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    question = str(payload.get("question", "")).lower()
    student_id = payload.get("student_id")
    if not student_id:
        raise HTTPException(status_code=400, detail="student_id is required")
    student = db.get(StudentProfile, int(student_id))
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if user.role == "student":
        own = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
        if not own or own.id != int(student_id):
            raise HTTPException(status_code=403, detail="Cannot use another student's data")
    data = analyze_student(db, int(student_id))
    risk = risk_assessment(db, int(student_id))
    weak = weak_topic_status(db, int(student_id))

    if "risk" in question or "why" in question:
        answer = f"Your rule-based risk level is {risk['risk_level']}. " + "; ".join(risk["reasons"])
    elif "lecture" in question or "attendance" in question:
        answer = f"Your current attendance is {data['attendance_percentage']}%. Use the attendance projection endpoint with upcoming lecture count to calculate a target."
    elif "subject" in question or "study" in question or "focus" in question:
        if weak["weak_topics"]:
            topics = ", ".join(topic["topic"] for topic in weak["weak_topics"][:3])
            answer = f"Based on mapped results, focus first on: {topics}. These are study priorities, not guaranteed diagnoses."
        else:
            answer = "No topic-level mapping is available yet. Focus on subjects with lower actual assessment percentages; add syllabus-topic mappings before a specific topic plan."
    else:
        answer = f"Your current overall rule-based score is {data['overall_score']}, attendance is {data['attendance_percentage']}%, and academic average is {data['academic_percentage']}%. This fallback coach uses authorized database values and does not use an external LLM."
    return {"answer": answer, "mode": "rule_based_fallback",
            "disclaimer": "Informational academic guidance only; not a guaranteed outcome."}


FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="static")


@app.get("/")
def frontend():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/register")
def registration_page():
    return FileResponse(str(FRONTEND_DIR / "register.html"))
