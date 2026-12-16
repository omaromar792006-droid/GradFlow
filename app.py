from flask import Flask, request, redirect, url_for, session, render_template_string, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from pathlib import Path
from functools import wraps

app = Flask(__name__)
app.secret_key = "change-this-for-course-demo"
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

setup()

def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You do not have permission for this page.")
                return redirect(url_for("home"))
            return fn(*args, **kwargs)
        return wrapped
    return decorator

PAGE = """
<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GradFlow</title><style>
body{font-family:Arial;margin:0;background:#f4f6f8;color:#222}header{background:#25466b;color:white;padding:18px}
main{max-width:850px;margin:24px auto;padding:0 14px}a{color:#24558a}nav a{color:white;margin-right:14px}
.card{background:white;padding:16px;margin:14px 0;border-radius:8px;border:1px solid #ddd}
input,select,textarea{display:block;width:100%;max-width:520px;padding:9px;margin:6px 0 12px;box-sizing:border-box}
button{padding:9px 14px;background:#285b8f;color:white;border:0;border-radius:5px;cursor:pointer}
.danger{background:#a33}table{width:100%;border-collapse:collapse;background:white}td,th{border:1px solid #ddd;padding:8px;text-align:left}
.msg{background:#fff2c7;padding:10px;border-radius:5px;margin:10px 0}.small{color:#666;font-size:13px}
</style></head><body><header><h2>GradFlow</h2><div>Graduation Project Management System</div>
{% if session.get('user_id') %}<nav><a href="/">Home</a><a href="/logout">Logout</a></nav>{% endif %}</header>
<main>{% for m in get_flashed_messages() %}<div class="msg">{{m}}</div>{% endfor %}{{body|safe}}</main></body></html>
"""

def page(body, **kwargs):
    return render_template_string(PAGE, body=render_template_string(body, **kwargs))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        con=connect()
        user=con.execute("SELECT * FROM Users WHERE email=?",(request.form["email"].strip(),)).fetchone()
        con.close()
        if user and check_password_hash(user["password_hash"],request.form["password"]):
            session.update(user_id=user["user_id"],name=user["full_name"],role=user["role"])
            return redirect(url_for("home"))
        flash("Email or password is incorrect.")
    return page("""
    <div class="card"><h3>Login</h3><form method="post">
    Email<input name="email" type="email" required>
    Password<input name="password" type="password" required>
    <button>Login</button></form>
    <p class="small">Demo student: student@gradflow.local / student123<br>
    Supervisor: supervisor@gradflow.local / super123<br>
    Admin: admin@gradflow.local / admin123</p></div>""")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required()
def home():
    con=connect()
    role=session["role"]
    if role=="Student":
        team=con.execute("SELECT * FROM Teams WHERE leader_id=?",(session["user_id"],)).fetchone()
        projects=con.execute("""SELECT Projects.*,Teams.team_name,Users.full_name supervisor
          FROM Projects JOIN Teams USING(team_id) LEFT JOIN Users ON Users.user_id=Projects.supervisor_id
          WHERE Teams.leader_id=?""",(session["user_id"],)).fetchall()
        body="""<h3>Student page</h3><p>Welcome {{name}}</p>
        {% if not team %}<div class="card"><h3>Register team (FR-1)</h3><form method="post" action="/team">
        Team name<input name="team_name" required>
        <p>Enter 3 or 4 additional team members (leader is your account).</p>
        {% for i in range(1,5) %}Member {{i}} name<input name="n{{i}}">
        Member {{i}} email<input name="e{{i}}" type="email">{% endfor %}
        <button>Register team</button></form></div>{% else %}<div class="card"><b>Your team:</b> {{team.team_name}}</div>{% endif %}
        <div class="card"><h3>Project proposal (FR-2)</h3>
        {% if team %}<form method="post" action="/proposal"><input name="title" placeholder="Project title" required>
        <textarea name="description" placeholder="Description" required></textarea>
        <input name="domain" placeholder="Domain" required><button>Submit proposal</button></form>{% endif %}
        {% for p in projects %}<p><b>{{p.title}}</b> — {{p.status}}<br>{{p.description}}<br>Supervisor: {{p.supervisor or 'Not selected'}}</p>
        {% if p.status=='Pending' %}<form method="post" action="/proposal/{{p.project_id}}/edit">
        <input name="title" value="{{p.title}}" required><textarea name="description">{{p.description}}</textarea>
        <input name="domain" value="{{p.domain}}" required><button>Update proposal</button></form>
        <form method="post" action="/proposal/{{p.project_id}}/delete"><button class="danger">Delete proposal</button></form>{% endif %}
        {% if p.status in ['Pending','Supervisor Requested','Needs Revision'] %}<form method="post" action="/request/{{p.project_id}}">
        <select name="supervisor_id">{% for s in supervisors %}<option value="{{s.user_id}}">{{s.full_name}}</option>{% endfor %}</select>
        <button>Request supervisor (FR-3)</button></form>{% endif %}{% endfor %}</div>"""
        team=con.execute("SELECT * FROM Teams WHERE leader_id=?",(session["user_id"],)).fetchone()
        supervisors=con.execute("SELECT * FROM Users WHERE role='Supervisor'").fetchall()
        result=page(body,name=session["name"],team=team,projects=projects,supervisors=supervisors)
    elif role=="Supervisor":
        rows=con.execute("""SELECT Projects.*,Teams.team_name FROM Projects
        JOIN Teams USING(team_id) WHERE supervisor_id=?""",(session["user_id"],)).fetchall()
        body="""<h3>Supervisor page</h3><p>Welcome {{name}}</p><div class="card"><h3>Assigned proposals (FR-4)</h3>
        {% for p in rows %}<p><b>{{p.title}}</b> — {{p.team_name}} — {{p.status}}</p>
        <form method="post" action="/review/{{p.project_id}}"><select name="decision">
        <option>Approved</option><option>Rejected</option><option>Needs Revision</option></select>
        <input name="comment" placeholder="Comment (optional)"><button>Save decision</button></form>{% else %}No assigned proposals.{% endfor %}</div>"""
        result=page(body,name=session["name"],rows=rows)
    else:
        rows=con.execute("""SELECT Projects.project_id,Projects.title,Teams.team_name FROM Projects
        JOIN Teams USING(team_id) WHERE Projects.status='Approved' AND Projects.supervisor_id IS NOT NULL""").fetchall()
        schedules=con.execute("""SELECT Defenses.*,Projects.title,Teams.team_name FROM Defenses
        JOIN Projects USING(project_id) JOIN Teams USING(team_id)""").fetchall()
        body="""<h3>Coordinator page</h3><p>Welcome {{name}}</p><div class="card"><h3>Schedule defense (FR-5)</h3>
        <form method="post" action="/defense"><select name="project_id">{% for p in rows %}<option value="{{p.project_id}}">{{p.team_name}} — {{p.title}}</option>{% endfor %}</select>
        Date<input type="date" name="date" required>Time<input type="time" name="time" required>
        Room<input name="room" required><button>Save schedule</button></form></div>
        <div class="card"><h3>Current schedules</h3>{% for d in schedules %}
        <p>{{d.team_name}} — {{d.title}} — {{d.defense_date}} {{d.defense_time}} — {{d.location}}</p>
        <form method="post" action="/defense/{{d.defense_id}}/delete"><button class="danger">Cancel</button></form>{% else %}No schedules.{% endfor %}</div>"""
        result=page(body,name=session["name"],rows=rows,schedules=schedules)
    con.close()
    return result

@app.route("/team",methods=["POST"])
@login_required("Student")
def create_team():
    con=connect()
    if con.execute("SELECT 1 FROM Teams WHERE leader_id=?",(session["user_id"],)).fetchone():
        flash("You already registered a team.")
        return redirect("/")
    entries=[]
    for i in range(1,5):
        n=request.form.get(f"n{i}","").strip()
        e=request.form.get(f"e{i}","").strip()
        if n and e: entries.append((n,e))
        elif n or e:
            flash("Enter both name and email for each member.")
            con.close(); return redirect("/")
    if len(entries) not in (3,4):
        flash("Add 3 or 4 members; including you, the team must have 4–5 students.")
        con.close(); return redirect("/")
    try:
        cur=con.execute("INSERT INTO Teams(team_name,leader_id) VALUES(?,?)",(request.form["team_name"].strip(),session["user_id"]))
        tid=cur.lastrowid
        con.execute("UPDATE Users SET team_id=? WHERE user_id=?",(tid,session["user_id"]))
        for n,e in entries:
            con.execute("INSERT INTO Users(full_name,email,password_hash,role,team_id) VALUES(?,?,?,?,?)",
                        (n,e,generate_password_hash("student123"),"Student",tid))
        con.commit(); flash("Team registered.")
    except sqlite3.IntegrityError:
        con.rollback(); flash("A member email may already exist.")
    con.close(); return redirect("/")

@app.route("/proposal",methods=["POST"])
@login_required("Student")
def create_proposal():
    con=connect()
    team=con.execute("SELECT team_id FROM Teams WHERE leader_id=?",(session["user_id"],)).fetchone()
    if not team:
        flash("Register your team first.")
    else:
        try:
            con.execute("INSERT INTO Projects(team_id,title,description,domain) VALUES(?,?,?,?)",
              (team["team_id"],request.form["title"].strip(),request.form["description"].strip(),request.form["domain"].strip()))
            con.commit(); flash("Proposal submitted.")
        except sqlite3.IntegrityError: flash("Your team already has a proposal.")
    con.close(); return redirect("/")

@app.route("/proposal/<int:pid>/edit",methods=["POST"])
@login_required("Student")
def edit_proposal(pid):
    con=connect()
    con.execute("""UPDATE Projects SET title=?,description=?,domain=? WHERE project_id=? AND status='Pending'
    AND team_id IN (SELECT team_id FROM Teams WHERE leader_id=?)""",
    (request.form["title"],request.form["description"],request.form["domain"],pid,session["user_id"]))
    con.commit(); con.close(); flash("Proposal updated if it was still Pending."); return redirect("/")

@app.route("/proposal/<int:pid>/delete",methods=["POST"])
@login_required("Student")
def delete_proposal(pid):
    con=connect()
    con.execute("""DELETE FROM Projects WHERE project_id=? AND status='Pending'
    AND team_id IN (SELECT team_id FROM Teams WHERE leader_id=?)""",(pid,session["user_id"]))
    con.commit(); con.close(); flash("Pending proposal deleted if it belonged to your team."); return redirect("/")

@app.route("/request/<int:pid>",methods=["POST"])
@login_required("Student")
def request_supervisor(pid):
    con=connect()
    sid=int(request.form["supervisor_id"])
    count=con.execute("SELECT COUNT(*) FROM Projects WHERE supervisor_id=? AND status!='Rejected'",(sid,)).fetchone()[0]
    supervisor=con.execute("SELECT 1 FROM Users WHERE user_id=? AND role='Supervisor'",(sid,)).fetchone()
    owns=con.execute("""SELECT 1 FROM Projects JOIN Teams USING(team_id)
      WHERE project_id=? AND leader_id=?""",(pid,session["user_id"])).fetchone()
    if not supervisor or not owns: flash("Invalid supervisor or project.")
    elif count>=5: flash("This supervisor already has five teams.")
    else:
        con.execute("UPDATE Projects SET supervisor_id=?,status='Supervisor Requested' WHERE project_id=?",(sid,pid))
        con.commit(); flash("Supervisor request sent.")
    con.close(); return redirect("/")

@app.route("/review/<int:pid>",methods=["POST"])
@login_required("Supervisor")
def review(pid):
    con=connect()
    con.execute("""UPDATE Projects SET status=?,review_comment=? WHERE project_id=? AND supervisor_id=?""",
      (request.form["decision"],request.form.get("comment",""),pid,session["user_id"]))
    con.commit(); con.close(); flash("Review saved."); return redirect("/")

@app.route("/defense",methods=["POST"])
@login_required("Admin")
def create_defense():
    con=connect()
    eligible=con.execute("SELECT 1 FROM Projects WHERE project_id=? AND status='Approved' AND supervisor_id IS NOT NULL",
                         (request.form["project_id"],)).fetchone()
    if not eligible: flash("Only approved projects with a supervisor can be scheduled.")
    else:
        con.execute("""INSERT INTO Defenses(project_id,defense_date,defense_time,location)
          VALUES(?,?,?,?) ON CONFLICT(project_id) DO UPDATE SET defense_date=excluded.defense_date,
          defense_time=excluded.defense_time,location=excluded.location""",
          (request.form["project_id"],request.form["date"],request.form["time"],request.form["room"]))
        con.commit(); flash("Defense schedule saved.")
    con.close(); return redirect("/")

@app.route("/defense/<int:did>/delete",methods=["POST"])
@login_required("Admin")
def delete_defense(did):
    con=connect(); con.execute("DELETE FROM Defenses WHERE defense_id=?",(did,))
    con.commit(); con.close(); flash("Defense cancelled."); return redirect("/")

if __name__=="__main__":
    app.run(debug=True)
