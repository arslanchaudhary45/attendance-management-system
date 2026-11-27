#!/usr/bin/env python3
"""Attendance Management System — record student attendance and
calculate attendance percentages automatically.

Service layer: pure functions owning the data and rules. The CLI and
the Flask app (``app.py``) both call these functions.

Data lives in ``attendance.json`` next to this file. A session is one
class meeting (course + date); each record marks one student present,
absent or late for that session. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "attendance.json")

STATUSES = ("present", "absent", "late")
# Late counts as this fraction of a present day.
LATE_WEIGHT = 0.5
# Below this percentage a student is flagged as low attendance.
LOW_THRESHOLD = 75.0


class AttendanceError(ValueError):
    """Raised on invalid input or a missing record."""


def demo_data() -> dict:
    """Small realistic demo dataset (clearly marked demo data)."""
    return {
        "students": [
            {"id": 1, "name": "Arslan Nasir", "roll": "FA23-BSE-020"},
            {"id": 2, "name": "Ayesha Khan", "roll": "FA23-BSE-021"},
            {"id": 3, "name": "Bilal Ahmed", "roll": "FA23-BSE-022"},
            {"id": 4, "name": "Fatima Noor", "roll": "FA23-BSE-023"},
        ],
        "courses": [
            {"id": 1, "code": "CSC337", "title": "Advanced Web Technologies"},
            {"id": 2, "code": "CSC334", "title": "Parallel & Distributed Computing"},
        ],
        "sessions": [
            {"id": 1, "course_id": 1, "date": "2026-11-23", "topic": "REST APIs"},
            {"id": 2, "course_id": 1, "date": "2026-11-24", "topic": "GraphQL"},
            {"id": 3, "course_id": 2, "date": "2026-11-23", "topic": "Threads"},
        ],
        "records": [
            {"id": 1, "session_id": 1, "student_id": 1, "status": "present"},
            {"id": 2, "session_id": 1, "student_id": 2, "status": "present"},
            {"id": 3, "session_id": 1, "student_id": 3, "status": "absent"},
            {"id": 4, "session_id": 1, "student_id": 4, "status": "late"},
            {"id": 5, "session_id": 2, "student_id": 1, "status": "present"},
            {"id": 6, "session_id": 2, "student_id": 2, "status": "late"},
            {"id": 7, "session_id": 2, "student_id": 3, "status": "present"},
            {"id": 8, "session_id": 2, "student_id": 4, "status": "present"},
            {"id": 9, "session_id": 3, "student_id": 1, "status": "absent"},
            {"id": 10, "session_id": 3, "student_id": 2, "status": "present"},
        ],
    }


def empty_data() -> dict:
    """Return an empty store."""
    return {"students": [], "courses": [], "sessions": [], "records": []}


def load_data() -> dict:
    """Load the store, seeding demo data on first run."""
    if not os.path.exists(DATA_FILE):
        data = demo_data()
        save_data(data)
        return data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting fresh.",
                  file=sys.stderr)
            return empty_data()
    for key in empty_data():
        data.setdefault(key, [])
    return data


def save_data(data: dict) -> None:
    """Persist the store as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _next_id(items: list[dict]) -> int:
    return max((i["id"] for i in items), default=0) + 1


def _find(items: list[dict], item_id: int) -> dict | None:
    return next((i for i in items if i["id"] == item_id), None)


def _require(items: list[dict], item_id: int, what: str) -> dict:
    item = _find(items, item_id)
    if item is None:
        raise AttendanceError(f"No {what} with id {item_id}.")
    return item


def parse_date(value: str) -> str:
    """Validate a YYYY-MM-DD date string and return it unchanged."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise AttendanceError(
            f"Invalid date {value!r}: expected YYYY-MM-DD.")
    return value


# ---------------------------------------------------------------------------
# Students & courses
# ---------------------------------------------------------------------------

def add_student(name: str, roll: str) -> dict:
    """Add a student and return them."""
    name, roll = (name or "").strip(), (roll or "").strip()
    if not name:
        raise AttendanceError("Student name is required.")
    if not roll:
        raise AttendanceError("Roll number is required.")
    data = load_data()
    if any(s["roll"].lower() == roll.lower() for s in data["students"]):
        raise AttendanceError(f"Roll number {roll!r} already exists.")
    student = {"id": _next_id(data["students"]), "name": name, "roll": roll}
    data["students"].append(student)
    save_data(data)
    return student


def add_course(code: str, title: str) -> dict:
    """Add a course and return it."""
    code, title = (code or "").strip(), (title or "").strip()
    if not code or not title:
        raise AttendanceError("Course code and title are required.")
    data = load_data()
    if any(c["code"].lower() == code.lower() for c in data["courses"]):
        raise AttendanceError(f"Course code {code!r} already exists.")
    course = {"id": _next_id(data["courses"]), "code": code.upper(),
              "title": title}
    data["courses"].append(course)
    save_data(data)
    return course


def list_students() -> list[dict]:
    """Return all students."""
    return load_data()["students"]


def list_courses() -> list[dict]:
    """Return all courses."""
    return load_data()["courses"]


# ---------------------------------------------------------------------------
# Sessions & records
# ---------------------------------------------------------------------------

def add_session(course_id: int, on: str, topic: str = "") -> dict:
    """Create a class session for a course on a date."""
    data = load_data()
    _require(data["courses"], course_id, "course")
    parse_date(on)
    if any(s["course_id"] == course_id and s["date"] == on
           for s in data["sessions"]):
        raise AttendanceError(
            "A session for this course already exists on that date.")
    session = {"id": _next_id(data["sessions"]), "course_id": course_id,
               "date": on, "topic": (topic or "").strip()}
    data["sessions"].append(session)
    save_data(data)
    return session


def mark_attendance(session_id: int, student_id: int,
                    status: str) -> dict:
    """Mark (or update) one student's attendance for a session.

    Re-marking the same student in the same session updates the
    record instead of creating a duplicate.
    """
    status = (status or "").strip().lower()
    if status not in STATUSES:
        raise AttendanceError(
            f"Invalid status {status!r}: expected one of "
            f"{', '.join(STATUSES)}.")
    data = load_data()
    _require(data["sessions"], session_id, "session")
    _require(data["students"], student_id, "student")
    existing = next((r for r in data["records"]
                     if r["session_id"] == session_id
                     and r["student_id"] == student_id), None)
    if existing is not None:
        existing["status"] = status
        save_data(data)
        return existing
    record = {"id": _next_id(data["records"]), "session_id": session_id,
              "student_id": student_id, "status": status}
    data["records"].append(record)
    save_data(data)
    return record


def mark_all(session_id: int, status: str) -> int:
    """Mark every student with ``status`` for a session.

    Returns the number of records written.
    """
    data = load_data()
    _require(data["sessions"], session_id, "session")
    count = 0
    for student in data["students"]:
        mark_attendance(session_id, student["id"], status)
        count += 1
    return count


def delete_session(session_id: int) -> dict:
    """Delete a session and its attendance records."""
    data = load_data()
    session = _require(data["sessions"], session_id, "session")
    data["sessions"].remove(session)
    data["records"] = [r for r in data["records"]
                       if r["session_id"] != session_id]
    save_data(data)
    return session


# ---------------------------------------------------------------------------
# Percentages & reports
# ---------------------------------------------------------------------------

def attendance_percentage(student_id: int,
                          course_id: int | None = None) -> dict:
    """Return a student's attendance stats.

    ``percentage`` counts present as 1 and late as ``LATE_WEIGHT``.
    """
    data = load_data()
    student = _require(data["students"], student_id, "student")
    sessions = data["sessions"]
    if course_id is not None:
        _require(data["courses"], course_id, "course")
        sessions = [s for s in sessions if s["course_id"] == course_id]
    session_ids = {s["id"] for s in sessions}
    records = [r for r in data["records"]
               if r["student_id"] == student_id
               and r["session_id"] in session_ids]
    total = len(session_ids)
    present = sum(1 for r in records if r["status"] == "present")
    late = sum(1 for r in records if r["status"] == "late")
    absent = sum(1 for r in records if r["status"] == "absent")
    # Sessions with no record count as unmarked, not absent.
    marked = len(records)
    score = present + LATE_WEIGHT * late
    percentage = round(100 * score / total, 1) if total else None
    return {"student": student, "total_sessions": total,
            "marked": marked, "present": present, "late": late,
            "absent": absent, "unmarked": total - marked,
            "percentage": percentage}


def report(course_id: int | None = None) -> list[dict]:
    """Return per-student percentages, lowest first."""
    data = load_data()
    rows = [attendance_percentage(s["id"], course_id)
            for s in data["students"]]
    rows.sort(key=lambda r: (r["percentage"] is None,
                             r["percentage"] if r["percentage"] is not None
                             else 0))
    return rows


def low_attendance(course_id: int | None = None,
                   threshold: float = LOW_THRESHOLD) -> list[dict]:
    """Return students below ``threshold`` percent attendance."""
    return [r for r in report(course_id)
            if r["percentage"] is not None and r["percentage"] < threshold]


def session_sheet(session_id: int) -> dict:
    """Return a session with one row per student and their status."""
    data = load_data()
    session = _require(data["sessions"], session_id, "session")
    rows = []
    for student in data["students"]:
        record = next((r for r in data["records"]
                       if r["session_id"] == session_id
                       and r["student_id"] == student["id"]), None)
        rows.append({"student": student,
                     "status": record["status"] if record else None})
    return {"session": session, "rows": rows}


def stats() -> dict[str, int]:
    """Return headline counts."""
    data = load_data()
    return {"students": len(data["students"]),
            "courses": len(data["courses"]),
            "sessions": len(data["sessions"]),
            "records": len(data["records"])}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_student(args) -> int:
    try:
        if args.action == "add":
            s = add_student(args.name, args.roll)
            print(f"Added student [{s['id']}] {s['name']} ({s['roll']}).")
        else:
            students = list_students()
            if not students:
                print("No students yet.")
            for s in students:
                print(f"[{s['id']}] {s['name']} ({s['roll']})")
    except AttendanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_course(args) -> int:
    try:
        if args.action == "add":
            c = add_course(args.code, args.title)
            print(f"Added course [{c['id']}] {c['code']} — {c['title']}.")
        else:
            courses = list_courses()
            if not courses:
                print("No courses yet.")
            for c in courses:
                print(f"[{c['id']}] {c['code']} {c['title']}")
    except AttendanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_session(args) -> int:
    try:
        if args.action == "add":
            s = add_session(args.course, args.date, args.topic or "")
            print(f"Added session [{s['id']}] course {args.course} on "
                  f"{s['date']} ({s['topic'] or 'no topic'}).")
        elif args.action == "delete":
            s = delete_session(args.id)
            print(f"Deleted session [{s['id']}] on {s['date']}.")
        else:
            data = load_data()
            if not data["sessions"]:
                print("No sessions yet.")
            for s in data["sessions"]:
                print(f"[{s['id']}] course {s['course_id']} — {s['date']} "
                      f"({s['topic'] or 'no topic'})")
    except AttendanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_mark(args) -> int:
    try:
        if args.all:
            count = mark_all(args.session, args.status)
            print(f"Marked {count} student(s) {args.status} for session "
                  f"{args.session}.")
        else:
            if args.student is None:
                print("Error: --student is required (or use --all).",
                      file=sys.stderr)
                return 1
            mark_attendance(args.session, args.student, args.status)
            print(f"Marked student {args.student} {args.status} for "
                  f"session {args.session}.")
    except AttendanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_report(args) -> int:
    try:
        rows = report(args.course)
        if not rows:
            print("No students yet.")
            return 0
        for row in rows:
            s = row["student"]
            pct = (f"{row['percentage']}%" if row["percentage"] is not None
                   else "no sessions")
            flag = "  <-- LOW" if (row["percentage"] is not None
                                  and row["percentage"] < LOW_THRESHOLD) else ""
            print(f"{s['name']} ({s['roll']}): {pct} "
                  f"({row['present']} present, {row['late']} late, "
                  f"{row['absent']} absent of {row['total_sessions']}){flag}")
    except AttendanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_low(args) -> int:
    try:
        rows = low_attendance(args.course, args.threshold)
        if not rows:
            print(f"No students below {args.threshold}%.")
            return 0
        print(f"{len(rows)} student(s) below {args.threshold}%:")
        for row in rows:
            s = row["student"]
            print(f"  {s['name']} ({s['roll']}): {row['percentage']}%")
    except AttendanceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="attendance.py",
        description="Attendance Management System — record attendance "
                    "and calculate percentages automatically.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("student", help="Add or list students.")
    p.add_argument("action", choices=("add", "list"))
    p.add_argument("--name"); p.add_argument("--roll")
    p.set_defaults(func=cmd_student)

    p = sub.add_parser("course", help="Add or list courses.")
    p.add_argument("action", choices=("add", "list"))
    p.add_argument("--code"); p.add_argument("--title")
    p.set_defaults(func=cmd_course)

    p = sub.add_parser("session", help="Add, list or delete sessions.")
    p.add_argument("action", choices=("add", "list", "delete"))
    p.add_argument("--course", type=int); p.add_argument("--date")
    p.add_argument("--topic"); p.add_argument("--id", type=int)
    p.set_defaults(func=cmd_session)

    p = sub.add_parser("mark", help="Mark attendance for a session.")
    p.add_argument("session", type=int, help="Session id.")
    p.add_argument("--student", type=int, help="Student id.")
    p.add_argument("--status", choices=STATUSES, default="present")
    p.add_argument("--all", action="store_true",
                   help="Mark every student with this status.")
    p.set_defaults(func=cmd_mark)

    p = sub.add_parser("report", help="Show attendance percentages.")
    p.add_argument("--course", type=int, help="Filter to one course.")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("low", help="List students below a threshold.")
    p.add_argument("--course", type=int)
    p.add_argument("--threshold", type=float, default=LOW_THRESHOLD)
    p.set_defaults(func=cmd_low)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
