from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
import random


app = Flask(__name__)
CORS(app)

# =========================
# DATABASE CONFIG (FIXED)
# =========================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "timetable.db")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + DB_PATH
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# =========================
# MODELS
# =========================

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

class Class(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dept_id = db.Column(db.Integer)
    year = db.Column(db.String(10))
    division = db.Column(db.String(5))

class Batch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer)
    name = db.Column(db.String(5))

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20))
    name = db.Column(db.String(100))
    dept_id = db.Column(db.Integer)
    lecture_hours = db.Column(db.Integer)
    practical_hours = db.Column(db.Integer)

class Faculty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    dept_id = db.Column(db.Integer)

class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20))
    type = db.Column(db.String(20))

class TimeSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.String(10))
    start = db.Column(db.String(10))
    end = db.Column(db.String(10))
    slot_type = db.Column(db.String(20))

class Timetable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.String(10))
    slot_id = db.Column(db.Integer)
    class_id = db.Column(db.Integer)
    batch_id = db.Column(db.Integer, nullable=True)
    subject = db.Column(db.String(100))
    faculty = db.Column(db.String(100))
    room = db.Column(db.String(20))
    session_type = db.Column(db.String(20))

def insert_time_slots():
    if TimeSlot.query.first():
        return  # already inserted

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

    slots = [
        ("09:40", "10:40", "LECTURE"),
        ("10:40", "11:40", "LECTURE"),
        ("11:40", "12:40", "LECTURE"),
        ("12:40", "13:10", "BREAK"),
        ("13:10", "14:10", "LECTURE"),
        ("14:10", "15:10", "LECTURE"),
        ("15:10", "15:20", "BREAK"),
        ("15:20", "16:20", "LECTURE"),
        ("16:20", "17:20", "LECTURE"),
    ]

    for day in days:
        for start, end, slot_type in slots:
            ts = TimeSlot(
                day=day,
                start=start,
                end=end,
                slot_type=slot_type
            )
            db.session.add(ts)

    db.session.commit()
    print("✅ Time slots inserted")

def seed_sample_data():
    # Avoid duplicate seeding
    if Department.query.first():
        return

    # Departments
    cse = Department(name="Computer Engineering")
    ai = Department(name="Artificial Intelligence")
    db.session.add_all([cse, ai])
    db.session.commit()

    # Class
    ty_cse = Class(dept_id=cse.id, year="TY", division="A")
    db.session.add(ty_cse)
    db.session.commit()

    # Batches
    b1 = Batch(class_id=ty_cse.id, name="TB1")
    b2 = Batch(class_id=ty_cse.id, name="TB2")
    b3 = Batch(class_id=ty_cse.id, name="TB3")
    db.session.add_all([b1, b2, b3])

    # Subjects
    osy = Subject(
        code="315319",
        name="Operating System",
        dept_id=cse.id,
        lecture_hours=5,
        practical_hours=2
    )
    dbms = Subject(
        code="315320",
        name="DBMS",
        dept_id=cse.id,
        lecture_hours=4,
        practical_hours=2
    )
    db.session.add_all([osy, dbms])

    # Faculty
    f1 = Faculty(name="Prof. A", dept_id=cse.id)
    f2 = Faculty(name="Prof. B", dept_id=cse.id)
    db.session.add_all([f1, f2])

    # Rooms
    r1 = Room(name="R101", type="CLASSROOM")
    lab1 = Room(name="LAB1", type="LAB")
    db.session.add_all([r1, lab1])

    db.session.commit()
    print("✅ Sample data seeded")


# =========================
# GA FUNCTIONS  
# =========================
def get_valid_slots(day):
    return TimeSlot.query.filter_by(day=day, slot_type="LECTURE").all()

def is_free(day, slot_id, faculty, room):
    clash = Timetable.query.filter_by(
        day=day,
        slot_id=slot_id,
        faculty=faculty,
        room=room
    ).first()
    return clash is None

def clear_timetable():
    Timetable.query.delete()
    db.session.commit()

# =========================
# CREATE TABLES
# =========================
with app.app_context():
    # db.create_all()
    # print("✅ Database created at:", DB_PATH)
    insert_time_slots()
    seed_sample_data()

# =========================
# ROUTES
# =========================

@app.route("/department", methods=["POST"])
def add_department():
    data = request.json
    dept = Department(name=data["name"])
    db.session.add(dept)
    db.session.commit()
    return jsonify({"message": "Department added"})

@app.route("/departments")
def get_departments():
    depts = Department.query.all()
    return jsonify([d.name for d in depts])

@app.route("/generate-timetable", methods=["GET","POST"])
def generate_timetable():

    clear_timetable()

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

    classes = Class.query.all()
    subjects = Subject.query.all()
    faculties = Faculty.query.all()
    rooms = Room.query.all()

    for cls in classes:
        for subject in subjects:

            # -------------------------
            # LECTURE ALLOCATION
            # -------------------------
            lecture_count = subject.lecture_hours

            while lecture_count > 0:
                day = random.choice(days)
                slots = get_valid_slots(day)
                slot = random.choice(slots)
                faculty = random.choice(faculties).name
                room = random.choice([r.name for r in rooms if r.type == "CLASSROOM"])

                if is_free(day, slot.id, faculty, room):
                    tt = Timetable(
                        day=day,
                        slot_id=slot.id,
                        class_id=cls.id,
                        batch_id=None,
                        subject=subject.name,
                        faculty=faculty,
                        room=room,
                        session_type="LECTURE"
                    )
                    db.session.add(tt)
                    lecture_count -= 1

            # -------------------------
            # PRACTICAL ALLOCATION
            # -------------------------
            if subject.practical_hours > 0:
                batches = Batch.query.filter_by(class_id=cls.id).all()
                day = random.choice(days)
                slots = get_valid_slots(day)

                for i in range(len(slots) - 1):
                    s1 = slots[i]
                    s2 = slots[i + 1]

                    for batch in batches:
                        faculty = random.choice(faculties).name
                        lab = random.choice([r.name for r in rooms if r.type == "LAB"])

                        if is_free(day, s1.id, faculty, lab) and is_free(day, s2.id, faculty, lab):
                            tt1 = Timetable(
                                day=day,
                                slot_id=s1.id,
                                class_id=cls.id,
                                batch_id=batch.id,
                                subject=subject.name,
                                faculty=faculty,
                                room=lab,
                                session_type="PRACTICAL"
                            )
                            tt2 = Timetable(
                                day=day,
                                slot_id=s2.id,
                                class_id=cls.id,
                                batch_id=batch.id,
                                subject=subject.name,
                                faculty=faculty,
                                room=lab,
                                session_type="PRACTICAL"
                            )
                            db.session.add_all([tt1, tt2])
                    break

    db.session.commit()
    return jsonify({"message": "Timetable generated successfully"})


@app.route("/timeslots")
def get_timeslots():
    slots = TimeSlot.query.all()
    return jsonify([
        {
            "day": s.day,
            "start": s.start,
            "end": s.end,
            "type": s.slot_type
        } for s in slots
    ])

@app.route("/timetable")
def view_timetable():
    data = Timetable.query.all()
    return jsonify([
        {
            "day": t.day,
            "slot_id": t.slot_id,
            "class_id": t.class_id,
            "batch_id": t.batch_id,
            "subject": t.subject,
            "faculty": t.faculty,
            "room": t.room,
            "type": t.session_type
        } for t in data
    ])

# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)
