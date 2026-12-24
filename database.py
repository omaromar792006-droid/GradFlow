from werkzeug.security import generate_password_hash
import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("gradflow.db")

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def setup():
    con = connect()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS Users(
      user_id INTEGER PRIMARY KEY AUTOINCREMENT,
      full_name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      password_hash TEXT NOT NULL, role TEXT NOT NULL,
      team_id INTEGER,
      FOREIGN KEY(team_id) REFERENCES Teams(team_id)
    );
    CREATE TABLE IF NOT EXISTS Teams(
      team_id INTEGER PRIMARY KEY AUTOINCREMENT,
      team_name TEXT NOT NULL, leader_id INTEGER NOT NULL,
      created_at TEXT DEFAULT CURRENT_TIMESTAMP, status TEXT DEFAULT 'Active',
      FOREIGN KEY(leader_id) REFERENCES Users(user_id)
    );
    CREATE TABLE IF NOT EXISTS Projects(
      project_id INTEGER PRIMARY KEY AUTOINCREMENT,
      team_id INTEGER UNIQUE NOT NULL, title TEXT NOT NULL,
      description TEXT NOT NULL, domain TEXT NOT NULL,
      supervisor_id INTEGER, status TEXT DEFAULT 'Pending',
      review_comment TEXT,
      FOREIGN KEY(team_id) REFERENCES Teams(team_id),
      FOREIGN KEY(supervisor_id) REFERENCES Users(user_id)
    );
    CREATE TABLE IF NOT EXISTS Defenses(
      defense_id INTEGER PRIMARY KEY AUTOINCREMENT,
      project_id INTEGER UNIQUE NOT NULL, defense_date TEXT NOT NULL,
      defense_time TEXT NOT NULL, location TEXT NOT NULL,
      schedule_status TEXT DEFAULT 'Scheduled',
      FOREIGN KEY(project_id) REFERENCES Projects(project_id)
    );
    """)
    # Demo accounts. Change passwords after first run if needed.
    demo = [
      ("Student Leader", "student@gradflow.local", "student123", "Student"),
      ("Dr. Supervisor", "supervisor@gradflow.local", "super123", "Supervisor"),
      ("Coordinator", "admin@gradflow.local", "admin123", "Admin")
    ]
    for name,email,pw,role in demo:
        con.execute("INSERT OR IGNORE INTO Users(full_name,email,password_hash,role) VALUES(?,?,?,?)",
                    (name,email,generate_password_hash(pw),role))
    con.commit()
    con.close()
