#!/usr/bin/env python3
"""Attendance Management System — web UI (Flask).

Reuses the logic in attendance.py; this file only adds HTTP routes
and pages. Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works: python3 attendance.py --help
"""

import os
import sys

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import attendance

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Attendance Management System"
APP_TAGLINE = "Record attendance, percentages calculated automatically"


@app.context_processor
def inject_globals():
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index():
    course_id = request.args.get("course", type=int)
    data = attendance.load_data()
    courses = {c["id"]: c for c in data["courses"]}
    rows = attendance.report(course_id)
    for row in rows:
        row["low"] = (row["percentage"] is not None
                      and row["percentage"] < attendance.LOW_THRESHOLD)
    return render_template("index.html", stats=attendance.stats(),
                           students=data["students"],
                           courses=data["courses"], courses_by_id=courses,
                           sessions=data["sessions"], rows=rows,
                           course_id=course_id,
                           threshold=attendance.LOW_THRESHOLD,
                           statuses=attendance.STATUSES)


@app.route("/student/add", methods=["POST"])
def add_student():
    try:
        student = attendance.add_student(request.form.get("name", ""),
                                         request.form.get("roll", ""))
        flash(f"Added student [{student['id']}] {student['name']}.",
              "success")
    except attendance.AttendanceError as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/course/add", methods=["POST"])
def add_course():
    try:
        course = attendance.add_course(request.form.get("code", ""),
                                       request.form.get("title", ""))
        flash(f"Added course [{course['id']}] {course['code']}.", "success")
    except attendance.AttendanceError as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/session/add", methods=["POST"])
def add_session():
    try:
        session = attendance.add_session(
            int(request.form.get("course_id", 0) or 0),
            request.form.get("date", ""), request.form.get("topic", ""))
        flash(f"Added session [{session['id']}] on {session['date']}.",
              "success")
    except (attendance.AttendanceError, ValueError) as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/session/<int:session_id>/delete", methods=["POST"])
def delete_session(session_id):
    try:
        attendance.delete_session(session_id)
        flash(f"Deleted session [{session_id}].", "success")
    except attendance.AttendanceError as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/session/<int:session_id>")
def session_sheet(session_id):
    try:
        sheet = attendance.session_sheet(session_id)
    except attendance.AttendanceError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("session.html", sheet=sheet,
                           statuses=attendance.STATUSES)


@app.route("/session/<int:session_id>/mark", methods=["POST"])
def mark(session_id):
    try:
        attendance.mark_attendance(session_id,
                                   int(request.form.get("student_id", 0)
                                       or 0),
                                   request.form.get("status", "present"))
        flash("Attendance recorded.", "success")
    except (attendance.AttendanceError, ValueError) as exc:
        flash(str(exc), "error")
    return redirect(url_for("session_sheet", session_id=session_id))


@app.route("/session/<int:session_id>/mark-all", methods=["POST"])
def mark_all(session_id):
    try:
        count = attendance.mark_all(session_id,
                                    request.form.get("status", "present"))
        flash(f"Marked {count} student(s).", "success")
    except (attendance.AttendanceError, ValueError) as exc:
        flash(str(exc), "error")
    return redirect(url_for("session_sheet", session_id=session_id))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
