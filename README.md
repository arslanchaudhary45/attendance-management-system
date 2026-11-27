# Attendance Management System

Record student attendance and calculate attendance percentages automatically. Data is stored in `attendance.json` next to the code. Use it from the
command line or from the web app below. The project ships with a
small amount of realistic demo data so the interface is not empty
on first run.

## Web app

```bash
cd attendance-management-system
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. Add students, courses and class sessions; mark attendance per student (present/absent/late) on a session sheet; see per-student percentages with low-attendance flags. Set the `PORT`
environment variable to run on a different port.

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Command line

```bash
cd attendance-management-system
python3 attendance.py --help
```

## Commands

### Students and courses

```bash
python3 attendance.py student add --name "Arslan Nasir" --roll FA23-BSE-020
python3 attendance.py student list
python3 attendance.py course add --code CSC337 --title "Advanced Web Technologies"
python3 attendance.py course list
```

### Sessions

```bash
python3 attendance.py session add --course 1 --date 2026-11-23 --topic "REST APIs"
python3 attendance.py session list
python3 attendance.py session delete --id 1
```

### Mark attendance

```bash
python3 attendance.py mark 1 --student 1 --status present
python3 attendance.py mark 1 --status present --all        # mark everyone
```

### Reports

```bash
python3 attendance.py report                  # percentages for everyone
python3 attendance.py report --course 1       # one course only
python3 attendance.py low                     # students below 75%
python3 attendance.py low --threshold 80
```

## Tests

```bash
pip install pytest
python3 -m pytest tests/ -q
```

## Data

Data is saved in `attendance.json` in this folder: students, courses, sessions and attendance records. Present counts as 1, late counts as 0.5; students below 75% are flagged as low attendance.
