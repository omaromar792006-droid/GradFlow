# GradFlow — Very Simple MVP

A small coursework prototype for Software Engineering.

## Run on Windows / VS Code
```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```
Open http://127.0.0.1:5000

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

## Database
Exactly four tables: Users, Teams, Projects, Defenses.
Passwords are hashed. Access is role-based.
This is a local teaching prototype, not a production system.
