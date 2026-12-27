# Course Registration System

**Live demo:** https://course-registration-system-eys4.onrender.com

_Hosted on Render's free plan, so the first load can take about a minute._

A student onboarding and course registration app: create an account, pick a plan, then enroll in or drop courses.

## Demo login

| Role | Email | Password |
|---|---|---|
| Student | `student@crs.local` | `student123` |

## Features

- Two-step sign up (details, then plan)
- Email and password login with hashed passwords
- Course list with seat limits
- Enroll and drop courses

## Built with

Python, Flask, Flask-SQLAlchemy, SQLite, HTML, CSS

## Run locally

```bash
git clone https://github.com/ykxx9/course-registration-system.git
cd course-registration-system
pip install -r requirements.txt
python main.py
```

Then open http://127.0.0.1:8080

## Good to know

- Plans and prices are placeholders, there is no payment step.
- This is a demo. Data is stored in SQLite and resets when the app is redeployed.
