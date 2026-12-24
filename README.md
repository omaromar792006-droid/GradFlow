# GradFlow — Very Simple MVP

A small coursework prototype for Software Engineering.

## Project idea
GradFlow is a small website for graduation projects. Students register a team and send a project proposal. The supervisor reviews it, and the admin sets the defense date.

## Technologies
- Python and Flask
- SQLite database
- HTML and CSS

## Run on Windows / VS Code
Python must be installed first.
```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```
Open http://127.0.0.1:5000

The database file `gradflow.db` is created the first time you run the app.

## Demo accounts
- Student: student@gradflow.local / student123
- Supervisor: supervisor@gradflow.local / super123
- Admin: admin@gradflow.local / admin123

## Included scope
- FR-1 Team registration (leader + 3–4 other members)
- FR-2 Submit, view, edit and delete a Pending proposal
- FR-3 Request a supervisor; a supervisor cannot exceed five active assigned projects
- FR-4 Supervisor approves, rejects, or requests revision
- FR-5 Admin schedules or cancels defense for an approved proposal

## 3-Tier structure
1. UI: the pages in the `templates` folder
2. Logic: `app.py` checks the user role and the rules
3. Database: `database.py` connects to SQLite and creates the tables

## Database
Exactly four tables: Users, Teams, Projects, Defenses.

| Table | What it saves |
|---|---|
| Users | Name, email, password and role |
| Teams | Team name and team leader |
| Projects | Proposal, supervisor and status |
| Defenses | Defense date, time and room |

Passwords are hashed. Access is role-based.
This is a local teaching prototype, not a production system.

## Files
```
app.py             main code (FR-1 to FR-5)
database.py        database connection and tables
templates/         HTML pages
tests/             test code
TEST_CASES.md      test cases and results
USER_GUIDE.md      how to use the website
requirements.txt   needed library
```

## Tests
```powershell
python -m unittest discover -s tests -v
```
