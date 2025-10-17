from flask import Flask, jsonify, request, session, render_template, redirect, url_for
from models import db, bcrypt, Student, Admin

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "your_secret_key"

db.init_app(app)
bcrypt.init_app(app)

with app.app_context():
    db.create_all()
    if not Admin.query.filter_by(username="admin").first():
        admin = Admin(username="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("Default admin created!")

# ----------------- HTML FRONTEND ROUTES -----------------

@app.route("/")
def home():
    return render_template("login.html")  # Redirect to login page

# Student registration page
@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        data = request.form
        name = data.get("name")
        email = data.get("email")
        dob = data.get("dob")
        course = data.get("course")
        marks = data.get("marks")
        password = data.get("password")

        if Student.query.filter_by(email=email).first():
            return "Email already registered"

        student = Student(name=name, email=email, dob=dob, course=course, marks=marks)
        student.set_password(password)
        db.session.add(student)
        db.session.commit()
        return redirect(url_for("student_login_page"))

    return render_template("register.html")

# Student login page
@app.route("/student/login", methods=["GET", "POST"])
def student_login_page():
    if request.method == "POST":
        data = request.form
        email = data.get("email")
        password = data.get("password")

        student = Student.query.filter_by(email=email).first()
        if not student or not student.check_password(password):
            return "Invalid email or password"

        session["student_id"] = student.id
        return redirect(url_for("student_form_page"))

    return render_template("login.html")

# Student form page
@app.route("/student/form", methods=["GET", "POST"])
def student_form_page():
    student_id = session.get("student_id")
    if not student_id:
        return redirect(url_for("student_login_page"))

    student = Student.query.get(student_id)
    if request.method == "POST":
        data = request.form
        student.name = data.get("name", student.name)
        student.dob = data.get("dob", student.dob)
        student.course = data.get("course", student.course)
        student.marks = data.get("marks", student.marks)
        student.status = "Pending"
        db.session.commit()
        return redirect(url_for("student_status_page"))

    return render_template("student_form.html", student=student)

# Student status page
@app.route("/student/status")
def student_status_page():
    student_id = session.get("student_id")
    if not student_id:
        return redirect(url_for("student_login_page"))

    student = Student.query.get(student_id)
    return render_template("status.html", student=student)

# Admin login page
@app.route("/admin", methods=["GET", "POST"])
def admin_login_page():
    if request.method == "POST":
        data = request.form
        username = data.get("username")
        password = data.get("password")

        admin = Admin.query.filter_by(username=username).first()
        if not admin or not admin.check_password(password):
            return "Invalid username or password"

        session["admin_id"] = admin.id
        return redirect(url_for("admin_dashboard_page"))

    return render_template("admin_login.html")

# Admin dashboard page
@app.route("/admin/dashboard")
def admin_dashboard_page():
    admin_id = session.get("admin_id")
    if not admin_id:
        return redirect(url_for("admin_login_page"))

    students = Student.query.all()
    return render_template("admin_dashboard.html", students=students)

# ----------------- EXISTING API ROUTES -----------------
# Keep your JSON routes for API or Postman if needed
@app.route("/student/register_api", methods=["POST"])
def student_register():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400
    name = data.get("name")
    email = data.get("email")
    dob = data.get("dob")
    course = data.get("course")
    marks = data.get("marks")
    password = data.get("password")
    if Student.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 400
    student = Student(name=name, email=email, dob=dob, course=course, marks=marks)
    student.set_password(password)
    db.session.add(student)
    db.session.commit()
    return jsonify({"message": "Student registered successfully!"}), 201

@app.route("/student/login_api", methods=["POST"])
def student_login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    student = Student.query.filter_by(email=email).first()
    if not student or not student.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401
    session["student_id"] = student.id
    return jsonify({"message": "Login successful!", "student_id": student.id})

@app.route("/student/submit_form_api", methods=["POST"])
def submit_form():
    student_id = session.get("student_id")
    if not student_id:
        return jsonify({"error": "Student not logged in"}), 401
    data = request.get_json()
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    student.name = data.get("name", student.name)
    student.dob = data.get("dob", student.dob)
    student.course = data.get("course", student.course)
    student.marks = data.get("marks", student.marks)
    student.status = "Pending"
    db.session.commit()
    return jsonify({"message": "Admission form submitted successfully!", "status": student.status})

@app.route("/student/status_api", methods=["GET"])
def check_status():
    student_id = session.get("student_id")
    if not student_id:
        return jsonify({"error": "Student not logged in"}), 401
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    return jsonify({
        "name": student.name,
        "course": student.course,
        "status": student.status
    })

@app.route("/admin/students_api", methods=["GET"])
def view_students():
    admin_id = session.get("admin_id")
    if not admin_id:
        return jsonify({"error": "Admin not logged in"}), 401
    students = Student.query.all()
    result = []
    for s in students:
        result.append({
            "id": s.id,
            "name": s.name,
            "email": s.email,
            "dob": s.dob,
            "course": s.course,
            "marks": s.marks,
            "status": s.status
        })
    return jsonify(result)

@app.route("/admin/student/<int:student_id>/reject_api", methods=["POST"])
def reject_student_api(student_id):
    admin_id = session.get("admin_id")
    if not admin_id:
        return jsonify({"error": "Admin not logged in"}), 401
    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    student.status = "Rejected"
    db.session.commit()
    return jsonify({"message": f"Student {student.name} rejected"})


@app.route("/admin/student/<int:student_id>/approve_api", methods=["POST"])
def approve_student_api(student_id):
    admin_id = session.get("admin_id")
    if not admin_id:
        return jsonify({"error": "Admin not logged in"}), 401

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    student.status = "Approved"
    db.session.commit()
    return jsonify({"message": f"Student {student.name} approved"})


# ----------------- RUN SERVER -----------------
if __name__ == '__main__':
    app.run(debug=True)

