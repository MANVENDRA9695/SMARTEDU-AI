from app.database.database import SessionLocal, Base, engine
from app.core.security import hash_password
from app.models.models import CodingProfile, StudentProfile, User


Base.metadata.create_all(bind=engine)
db = SessionLocal()

roll_number = "2415001888"
email = f"{roll_number}@student.gla.demo"
user = db.query(User).filter(User.email == email).first()

if not user:
    user = User(
        name="GLA University Student",
        email=email,
        password_hash=hash_password("XXQ2"),
        role="student",
        is_active=True,
    )
    db.add(user)
    db.flush()

profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
if not profile:
    profile = StudentProfile(
        user_id=user.id,
        enrollment_number=roll_number,
        course="B.Tech Computer Science",
        semester=1,
        section="A",
        academic_year="2026-27",
    )
    db.add(profile)
    db.flush()
else:
    profile.enrollment_number = roll_number
    profile.course = "B.Tech Computer Science"

coding = db.query(CodingProfile).filter(CodingProfile.student_id == profile.id).first()
if not coding:
    db.add(CodingProfile(student_id=profile.id))

user.password_hash = hash_password("XXQ2")
user.is_active = True
db.commit()
db.close()
print("GLA student account ready: roll number 2415001888")
