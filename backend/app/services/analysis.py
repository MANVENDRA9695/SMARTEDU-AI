from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    Attendance,
    AcademicMark,
    Assessment,
    CodingActivity,
    ClassSession,
    SyllabusTopic,
    TopicAssessment,
)
import math


def attendance_percentage(db: Session, student_id: int, subject_id: int | None = None) -> float:
    attended_query = db.query(Attendance).join(ClassSession, Attendance.session_id == ClassSession.id).filter(
        Attendance.student_id == student_id
    )
    conducted_query = db.query(ClassSession)
    if subject_id:
        attended_query = attended_query.filter(ClassSession.subject_id == subject_id)
        conducted_query = conducted_query.filter(ClassSession.subject_id == subject_id)

    conducted_ids = {row.id for row in conducted_query.all()}
    attended = attended_query.filter(Attendance.status == "present").filter(
        Attendance.session_id.in_(conducted_ids)
    ).count() if conducted_ids else 0
    conducted = len(conducted_ids)
    return round(attended / conducted * 100, 2) if conducted else 0.0


def academic_percentage(db: Session, student_id: int) -> tuple[float, list[float]]:
    rows = db.query(AcademicMark, Assessment).join(
        Assessment, AcademicMark.assessment_id == Assessment.id
    ).filter(AcademicMark.student_id == student_id).order_by(Assessment.assessment_date).all()
    if not rows:
        return 0.0, []
    percentages = [round(mark.obtained_marks / assessment.maximum_marks * 100, 2)
                   for mark, assessment in rows]
    return round(sum(percentages) / len(percentages), 2), percentages


def analyze_student(db: Session, student_id: int) -> dict:
    attendance = attendance_percentage(db, student_id)
    academics, trend = academic_percentage(db, student_id)
    coding_count = db.query(func.coalesce(func.sum(CodingActivity.problems_solved), 0)).filter(
        CodingActivity.student_id == student_id
    ).scalar() or 0

    strengths = []
    improvements = []
    suggestions = []

    if attendance >= settings.attendance_warning_threshold:
        strengths.append("Good attendance consistency")
    else:
        improvements.append("Low attendance")
        suggestions.append("Attend at least 75% of scheduled classes and review missed topics.")

    if academics >= 75:
        strengths.append("Strong academic performance")
    elif academics > 0:
        improvements.append("Academic scores need improvement")
        suggestions.append("Create a subject-wise revision plan and discuss difficult topics with teachers.")

    if trend and len(trend) >= 3:
        if trend[-1] < trend[-2] < trend[-3]:
            improvements.append("Academic performance shows a declining trend")
            suggestions.append("Reduce the decline by reviewing recent assessments and preparing earlier.")
        elif trend[-1] > trend[-2]:
            strengths.append("Recent academic trend is improving")

    if coding_count >= 50:
        strengths.append("Consistent coding activity")
    else:
        improvements.append("Coding activity is low or not yet recorded")
        suggestions.append("Practice coding regularly and record progress on the coding profile.")

    if not trend:
        improvements.append("No academic marks are available")
        suggestions.append("Complete assessments and enter results to generate a complete academic analysis.")

    overall = round(attendance * 0.35 + academics * 0.45 + min(coding_count, 100) * 0.20, 2)
    return {
        "student_id": student_id,
        "overall_score": overall,
        "attendance_percentage": attendance,
        "academic_percentage": academics,
        "coding_problems_solved": coding_count,
        "academic_trend": trend,
        "strengths": strengths,
        "improvement_areas": improvements,
        "suggestions": suggestions,
        "method": "Rule-based explainable analysis; no trained ML model",
    }


def project_attendance(attended: int, conducted: int, upcoming: int,
                       required_percent: float) -> dict:
    required = required_percent / 100
    current = (attended / conducted * 100) if conducted else 0.0
    total_after = conducted + upcoming
    required_attended = math.ceil(required * total_after - 1e-9)
    minimum_attend = max(0, required_attended - attended)
    maximum_attendance = min(upcoming, max(0, upcoming))
    achievable = minimum_attend <= upcoming
    projected_if_all = ((attended + upcoming) / total_after * 100) if total_after else 0.0
    projected_if_none = (attended / total_after * 100) if total_after else 0.0

    return {
        "attended": attended,
        "conducted": conducted,
        "upcoming_lectures": upcoming,
        "required_percent": required_percent,
        "current_percent": round(current, 2),
        "minimum_additional_lectures": minimum_attend if achievable else None,
        "achievable": achievable,
        "projected_if_attend_all": round(projected_if_all, 2),
        "projected_if_attend_none": round(projected_if_none, 2),
        "explanation": (
            f"Attend {minimum_attend} of {upcoming} upcoming lectures to reach "
            f"{required_percent:.1f}%."
            if achievable
            else f"{required_percent:.1f}% cannot be reached within {upcoming} upcoming lectures."
        ),
    }


def risk_assessment(db: Session, student_id: int) -> dict:
    data = analyze_student(db, student_id)
    attendance = data["attendance_percentage"]
    academics = data["academic_percentage"]
    reasons = []
    level = "Low"

    if attendance < settings.risk_high_attendance:
        level = "High"
        reasons.append(f"Attendance is below {settings.risk_high_attendance:.0f}%")
    elif attendance < settings.risk_medium_attendance:
        level = "Medium"
        reasons.append(f"Attendance is below the {settings.risk_medium_attendance:.0f}% target")

    if academics > 0 and academics < settings.risk_high_academic:
        level = "High"
        reasons.append(f"Academic average is below {settings.risk_high_academic:.0f}%")
    elif academics > 0 and academics < settings.risk_medium_academic and level == "Low":
        level = "Medium"
        reasons.append(f"Academic average is below {settings.risk_medium_academic:.0f}%")

    if not reasons:
        reasons.append("No major low-attendance or low-academic-risk rule was triggered")

    return {
        "risk_level": level,
        "reasons": reasons,
        "attendance_percentage": attendance,
        "academic_percentage": academics,
        "method": "Transparent rule-based baseline; not a diagnosis or guarantee",
    }


def weak_topic_status(db: Session, student_id: int) -> dict:
    mappings = db.query(TopicAssessment).join(
        SyllabusTopic, TopicAssessment.topic_id == SyllabusTopic.id
    ).join(Assessment, TopicAssessment.assessment_id == Assessment.id).join(
        AcademicMark, AcademicMark.assessment_id == Assessment.id
    ).filter(AcademicMark.student_id == student_id).all()

    if not mappings:
        return {
            "status": "insufficient_data",
            "weak_topics": [],
            "message": "No mapped topic-level assessment results are available yet.",
        }

    weak_topics = []
    for mapping in mappings:
        topic = db.get(SyllabusTopic, mapping.topic_id)
        assessment = db.get(Assessment, mapping.assessment_id)
        mark = db.query(AcademicMark).filter(
            AcademicMark.student_id == student_id,
            AcademicMark.assessment_id == mapping.assessment_id,
        ).first()
        if topic and assessment and mark:
            percentage = mark.obtained_marks / assessment.maximum_marks * 100
            if percentage < 70:
                weak_topics.append({
                    "topic": topic.title,
                    "subtopic": topic.subtopic,
                    "difficulty": topic.difficulty,
                    "assessment_percentage": round(percentage, 2),
                })
    return {
        "status": "available",
        "weak_topics": weak_topics,
        "message": "Weak topics identified only from actual topic-assessment mappings.",
    }


def what_if(db: Session, student_id: int, next_score: float | None,
            remaining_attendance: float | None, study_hours: float | None) -> dict:
    base = analyze_student(db, student_id)
    score = base["academic_percentage"]
    attendance = base["attendance_percentage"]
    if next_score is not None:
        score = round((score + next_score) / 2, 2)
    if remaining_attendance is not None:
        attendance = round(remaining_attendance, 2)
    study_hours = study_hours or 0
    study_boost = min(10, round(study_hours * 0.5, 2))
    simulated_score = round(min(100, score + study_boost), 2)
    simulated_overall = round(
        attendance * 0.35 + simulated_score * 0.45 +
        min(base["coding_problems_solved"], 100) * 0.20,
        2,
    )
    return {
        "simulated": True,
        "base_academic_percentage": base["academic_percentage"],
        "simulated_academic_percentage": simulated_score,
        "base_attendance_percentage": base["attendance_percentage"],
        "simulated_attendance_percentage": attendance,
        "simulated_overall_score": simulated_overall,
        "assumptions": [
            "This is a transparent hypothetical scenario.",
            "Study hours provide a capped illustrative academic-score boost.",
            "No real prediction model is being used.",
        ],
    }
