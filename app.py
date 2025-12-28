from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Database config
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///timetable.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# =========================
# MODELS (ALL IN ONE FILE)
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
    name = db.Column(db.String(5))  # TB1/TB2/TB3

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
    type = db.Column(db.String(20))  # CLASSROOM / LAB

class TimeSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.String(10))
    start = db.Column(db.String(10))
    end = db.Column(db.String(10))
    slot_type = db.Column(db.String(20))  # LECTURE / BREAK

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

# =========================
# CREATE TABLES
# =========================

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


with app.app_context():
    db.create_all()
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

@app.route("/subject", methods=["POST"])
def add_subject():
    data = request.json
    sub = Subject(
        code=data["code"],
        name=data["name"],
        dept_id=data["dept_id"],
        lecture_hours=data["lecture_hours"],
        practical_hours=data["practical_hours"]
    )
    db.session.add(sub)
    db.session.commit()
    return jsonify({"message": "Subject added"})

@app.route("/generate-timetable", methods=["POST"])
def generate_timetable():
    tt = Timetable(
        day="Monday",
        slot_id=1,
        class_id=1,
        batch_id=None,
        subject="Operating System",
        faculty="Prof A",
        room="R101",
        session_type="LECTURE"
    )
    db.session.add(tt)
    db.session.commit()
    return jsonify({"message": "Dummy timetable generated"})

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



# =========================
# RUN APP
# =========================

if __name__ == "__main__":
    app.run(debug=True)
