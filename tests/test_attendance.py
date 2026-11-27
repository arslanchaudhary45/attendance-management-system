"""Tests for attendance.py core logic."""

import pytest

import attendance
from attendance import (
    AttendanceError, add_course, add_session, add_student,
    attendance_percentage, low_attendance, mark_attendance, report,
)


@pytest.fixture(autouse=True)
def _tmp_data(tmp_path, monkeypatch):
    monkeypatch.setattr(attendance, "DATA_FILE",
                        str(tmp_path / "attendance.json"))
    monkeypatch.setattr(attendance, "demo_data", attendance.empty_data)


def _setup():
    s1 = add_student("Arslan", "R1")
    s2 = add_student("Ayesha", "R2")
    course = add_course("CSC337", "Web Tech")
    session = add_session(course["id"], "2026-11-23", "REST APIs")
    return s1, s2, course, session


def test_mark_and_percentage():
    s1, s2, _, session = _setup()
    mark_attendance(session["id"], s1["id"], "present")
    mark_attendance(session["id"], s2["id"], "late")
    assert attendance_percentage(s1["id"])["percentage"] == 100.0
    assert attendance_percentage(s2["id"])["percentage"] == 50.0


def test_remark_updates_instead_of_duplicating():
    s1, _, _, session = _setup()
    mark_attendance(session["id"], s1["id"], "present")
    mark_attendance(session["id"], s1["id"], "absent")
    row = attendance_percentage(s1["id"])
    assert row["percentage"] == 0.0
    assert row["marked"] == 1


def test_invalid_status_rejected():
    s1, _, _, session = _setup()
    with pytest.raises(AttendanceError):
        mark_attendance(session["id"], s1["id"], "maybe")


def test_duplicate_session_date_rejected():
    _, _, course, _ = _setup()
    with pytest.raises(AttendanceError):
        add_session(course["id"], "2026-11-23")


def test_low_attendance_flag():
    s1, s2, _, session = _setup()
    mark_attendance(session["id"], s1["id"], "present")
    mark_attendance(session["id"], s2["id"], "absent")
    low = low_attendance()
    assert [r["student"]["id"] for r in low] == [s2["id"]]
    assert report()[0]["student"]["id"] == s2["id"]  # lowest first
