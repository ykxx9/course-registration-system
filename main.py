import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or os.urandom(24)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "registration.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

db = SQLAlchemy(app)


# ===========================
# Database Models
# ===========================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    plan = db.Column(db.String(20), default="free")


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)
    title = db.Column(db.String(100), nullable=False)
    credits = db.Column(db.Integer, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)


class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", "course_id"),)


# Starter courses and a demo account, added on first run
def seed_data():
    if Course.query.count() == 0:
        starter_courses = [
            ("CS101", "Introduction to Programming", 4, 60),
            ("CS201", "Data Structures & Algorithms", 4, 50),
            ("CS205", "Database Management Systems", 3, 45),
            ("CS301", "Web Application Development", 3, 40),
            ("AI210", "Foundations of Machine Learning", 4, 35),
        ]
        for code, title, credits, capacity in starter_courses:
            db.session.add(Course(code=code, title=title, credits=credits, capacity=capacity))
    if not User.query.filter_by(email="student@crs.local").first():
        db.session.add(User(username="student", email="student@crs.local",
                            password=generate_password_hash("student123")))
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_data()


def current_user():
    if "user_id" not in session:
        return None
    return db.session.get(User, session["user_id"])


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            session.clear()
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


# ===========================
# Routes
# ===========================
@app.route("/")
def home():
    if current_user():
        return redirect(url_for("dashboard"))
    return render_template("login/login_page.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome back, {user.username}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login/signin.html")


@app.route("/register", methods=["GET", "POST"])
@app.route("/login/setup1", methods=["GET", "POST"])
def login_setup1():
    if request.method == "POST":
        first_name = request.form.get("firstName", "").strip()
        last_name = request.form.get("lastName", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "warning")
            return redirect(url_for("login_setup1"))

        # Check if user already exists
        if User.query.filter((User.username == email) | (User.email == email)).first():
            flash("An account with that email already exists.", "warning")
            return redirect(url_for("login_setup1"))

        user = User(username=email, email=email, first_name=first_name, last_name=last_name,
                    phone=phone, password=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()

        session.clear()
        session["user_id"] = user.id
        return redirect(url_for("login_setup2"))

    return render_template("login/setup1.html")


@app.route("/login/setup2", methods=["GET", "POST"])
@login_required
def login_setup2():
    if request.method == "POST":
        plan = request.form.get("plan", "free")
        if plan in ("free", "basic", "standard", "premium"):
            current_user().plan = plan
            db.session.commit()
        return redirect(url_for("dashboard"))
    return render_template("login/setup2.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    courses = []
    for c in Course.query.order_by(Course.code).all():
        courses.append({
            "id": c.id, "code": c.code, "title": c.title, "credits": c.credits,
            "capacity": c.capacity,
            "enrolled_count": Enrollment.query.filter_by(course_id=c.id).count(),
        })
    enrolled_ids = {e.course_id for e in Enrollment.query.filter_by(user_id=session["user_id"])}
    return render_template("dashboard.html", user=current_user(), courses=courses, enrolled_ids=enrolled_ids)


@app.route("/enroll/<int:course_id>", methods=["POST"])
@login_required
def enroll(course_id):
    course = db.get_or_404(Course, course_id)
    if Enrollment.query.filter_by(user_id=session["user_id"], course_id=course.id).first():
        flash("You are already enrolled in this course.", "info")
    elif Enrollment.query.filter_by(course_id=course.id).count() >= course.capacity:
        flash("Course is already full.", "warning")
    else:
        db.session.add(Enrollment(user_id=session["user_id"], course_id=course.id))
        db.session.commit()
        flash(f"Enrolled in {course.code} - {course.title}.", "success")
    return redirect(url_for("dashboard"))


@app.route("/drop/<int:course_id>", methods=["POST"])
@login_required
def drop_course(course_id):
    Enrollment.query.filter_by(user_id=session["user_id"], course_id=course_id).delete()
    db.session.commit()
    flash("Course dropped.", "info")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", 8080)), debug=os.getenv("FLASK_DEBUG") == "1")
