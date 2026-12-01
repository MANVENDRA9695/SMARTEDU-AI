from app.services.analysis import attendance_percentage


def test_attendance_formula_is_zero_without_sessions():
    from app.database.database import SessionLocal
    db = SessionLocal()
    assert attendance_percentage(db, 999999) == 0.0
    db.close()


def test_attendance_projection_requires_lectures():
    from app.services.analysis import project_attendance
    result = project_attendance(attended=22, conducted=40, upcoming=10, required_percent=60)
    assert result["current_percent"] == 55.0
    assert result["minimum_additional_lectures"] == 8
    assert result["achievable"] is True


def test_attendance_projection_is_not_achievable():
    from app.services.analysis import project_attendance
    result = project_attendance(attended=10, conducted=40, upcoming=5, required_percent=75)
    assert result["achievable"] is False
    assert result["minimum_additional_lectures"] is None


def test_what_if_is_explicitly_simulated():
    from app.database.database import SessionLocal
    from app.services.analysis import what_if
    db = SessionLocal()
    result = what_if(db, 999999, next_score=90, remaining_attendance=80, study_hours=10)
    assert result["simulated"] is True
    db.close()
