import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "crs-dev-secret-key")

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crs.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            first_name TEXT,
            last_name TEXT,
            phone TEXT,
            role TEXT DEFAULT 'student',
            plan TEXT DEFAULT 'standard',
            password TEXT NOT NULL
        );
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            credits INTEGER NOT NULL,
            capacity INTEGER NOT NULL
        );
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            UNIQUE(user_id, course_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(course_id) REFERENCES courses(id)
        );
    """)
    # Seed starter courses if table is empty
    count = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    if count == 0:
        starter_courses = [
            ("CS101", "Introduction to Programming", 4, 60),
            ("CS201", "Data Structures & Algorithms", 4, 50),
            ("CS205", "Database Management Systems", 3, 45),
            ("CS301", "Web Application Development", 3, 40),
            ("AI210", "Foundations of Machine Learning", 4, 35),
        ]
        conn.executemany(
            "INSERT INTO courses(code, title, credits, capacity) VALUES(?, ?, ?, ?)",
            starter_courses,
        )
    conn.commit()
    conn.close()


init_db()


@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = (request.form.get('username') or request.form.get('email') or '').strip()
        password = request.form.get('password', '')

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (identifier, identifier),
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for('dashboard'))

        flash("Invalid username/email or password.", "danger")
        return redirect(url_for('login'))

    return render_template('login/login_page.html')


@app.route('/register', methods=['GET', 'POST'])
@app.route('/login/setup1', methods=['GET', 'POST'])
def login_setup1():
    if request.method == 'POST':
        first_name = request.form.get('firstName', '').strip()
        last_name = request.form.get('lastName', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        role = request.form.get('role', 'student').strip()
        password = request.form.get('password', '')
        username = (request.form.get('username') or email.split('@')[0] or first_name).strip()

        if not email or not password:
            flash("Email and password are required.", "warning")
            return redirect(url_for('login_setup1'))

        conn = get_db()
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (username, email),
        ).fetchone()
        if existing:
            conn.close()
            flash("An account with that email or username already exists.", "warning")
            return redirect(url_for('login_setup1'))

        hashed = generate_password_hash(password)
        cur = conn.execute(
            "INSERT INTO users(username, email, first_name, last_name, phone, role, password) VALUES(?, ?, ?, ?, ?, ?, ?)",
            (username, email, first_name, last_name, phone, role, hashed),
        )
        conn.commit()
        user_id = cur.lastrowid
        conn.close()

        session['user_id'] = user_id
        session['username'] = username
        return redirect(url_for('login_setup2'))

    return render_template('login/setup1.html')


@app.route('/login/setup2', methods=['GET', 'POST'])
def login_setup2():
    if 'user_id' not in session:
        return redirect(url_for('login_setup1'))
    if request.method == 'POST':
        plan = request.form.get('plan', 'standard')
        conn = get_db()
        conn.execute("UPDATE users SET plan = ? WHERE id = ?", (plan, session['user_id']))
        conn.commit()
        conn.close()
        return redirect(url_for('dashboard'))
    return render_template('login/setup2.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    courses = conn.execute("""
        SELECT c.*, COUNT(e.id) AS enrolled_count
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        GROUP BY c.id
        ORDER BY c.code
    """).fetchall()
    enrolled_ids = {
        row['course_id']
        for row in conn.execute(
            "SELECT course_id FROM enrollments WHERE user_id = ?", (session['user_id'],)
        ).fetchall()
    }
    conn.close()
    return render_template('dashboard.html', user=user, courses=courses, enrolled_ids=enrolled_ids)


@app.route('/enroll/<int:course_id>', methods=['POST'])
def enroll(course_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    course = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    if course:
        enrolled_count = conn.execute(
            "SELECT COUNT(*) FROM enrollments WHERE course_id = ?", (course_id,)
        ).fetchone()[0]
        if enrolled_count < course['capacity']:
            conn.execute(
                "INSERT OR IGNORE INTO enrollments(user_id, course_id) VALUES(?, ?)",
                (session['user_id'], course_id),
            )
            conn.commit()
            flash(f"Enrolled in {course['code']} — {course['title']}.", "success")
        else:
            flash("Course is already full.", "warning")
    conn.close()
    return redirect(url_for('dashboard'))


@app.route('/drop/<int:course_id>', methods=['POST'])
def drop_course(course_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db()
    conn.execute(
        "DELETE FROM enrollments WHERE user_id = ? AND course_id = ?",
        (session['user_id'], course_id),
    )
    conn.commit()
    conn.close()
    flash("Course dropped.", "info")
    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8080, debug=True)
