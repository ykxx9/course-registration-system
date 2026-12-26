# Course Registration System (CRS)

A Flask web application for user onboarding, authentication, and student course registration backed by SQLite.

## Features
- User registration (`/register` / `/login/setup1`), plan selection (`/login/setup2`), and password-hashed session login/logout
- Student course catalog dashboard (`/dashboard`) with pre-seeded starter courses
- Enroll in courses (`/enroll/<course_id>`) with seat-capacity checks and drop courses (`/drop/<course_id>`)

## Tech Stack
- Python
- Flask
- Werkzeug Security
- SQLite
- HTML / CSS

## How to Run
```bash
pip install -r requirements.txt
python main.py
```

Open `http://127.0.0.1:8080` in your browser.
