from app import create_app, db
from app.models import User, Lab, AppBlocklist, LabSession
from datetime import date, time


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        if User.query.count() > 0:
            print("Database already seeded.")
            return

        # --- Admin ---
        admin = User(name="Admin User", email="admin@lab.com", role="admin", student_id=None)
        admin.set_password("admin123")

        # --- Tutors ---
        tutor1 = User(name="Dr. Priya Menon", email="tutor1@lab.com", role="tutor", student_id=None)
        tutor1.set_password("tutor123")
        tutor2 = User(name="Mr. Arjun Nair", email="tutor2@lab.com", role="tutor", student_id=None)
        tutor2.set_password("tutor123")

        # --- Students ---
        students = []
        student_data = [
            ("Adhithya Kumar", "student1@lab.com", "MCA2024001"),
            ("Preethi Rajan", "student2@lab.com", "MCA2024002"),
            ("Kiran Das", "student3@lab.com", "MCA2024003"),
            ("Divya Mohan", "student4@lab.com", "MCA2024004"),
            ("Srikanth V", "student5@lab.com", "MCA2024005"),
        ]
        for name, email, sid in student_data:
            s = User(name=name, email=email, role="student", student_id=sid)
            s.set_password("student123")
            students.append(s)

        db.session.add_all([admin, tutor1, tutor2] + students)
        db.session.flush()

        # --- Labs ---
        lab1 = Lab(name="Lab A - Programming", location="Block 1, Room 101", capacity=30, tutor_id=tutor1.id)
        lab2 = Lab(name="Lab B - Networking", location="Block 2, Room 205", capacity=25, tutor_id=tutor2.id)
        db.session.add_all([lab1, lab2])
        db.session.flush()

        # --- Blocklist ---
        blocked_apps = [
            AppBlocklist(lab_id=lab1.id, app_name="notepad.exe"),
            AppBlocklist(lab_id=lab1.id, app_name="chrome.exe"),
            AppBlocklist(lab_id=lab1.id, app_name="mspaint.exe"),
            AppBlocklist(lab_id=lab2.id, app_name="vlc.exe"),
            AppBlocklist(lab_id=lab2.id, app_name="discord.exe"),
        ]
        db.session.add_all(blocked_apps)

        # --- Sessions ---
        today = date.today()
        sess1 = LabSession(
            lab_id=lab1.id,
            tutor_id=tutor1.id,
            date=today,
            start_time=time(9, 0),
            end_time=time(11, 0),
            topic="Python Data Structures",
            max_students=30,
        )
        db.session.add(sess1)

        db.session.commit()
        print("✅ Database seeded successfully!")
        print("\n  Default credentials:")
        print("  Admin   : admin@lab.com / admin123")
        print("  Tutor 1 : tutor1@lab.com / tutor123")
        print("  Tutor 2 : tutor2@lab.com / tutor123")
        print("  Student : student1@lab.com / student123")
        print("  (students 1-5 all use password: student123)\n")


if __name__ == "__main__":
    seed()
