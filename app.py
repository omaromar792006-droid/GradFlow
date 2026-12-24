from flask import Flask, request, redirect, url_for, session, render_template, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from functools import wraps
from database import connect, setup

app = Flask(__name__)
app.secret_key = "change-this-for-course-demo"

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

def page(template, **kwargs):
    return render_template("base.html", body=render_template(template, **kwargs))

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
    return page("login.html")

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
        team=con.execute("SELECT * FROM Teams WHERE leader_id=?",(session["user_id"],)).fetchone()
        supervisors=con.execute("SELECT * FROM Users WHERE role='Supervisor'").fetchall()
        result=page("student.html",name=session["name"],team=team,projects=projects,supervisors=supervisors)
    elif role=="Supervisor":
        rows=con.execute("""SELECT Projects.*,Teams.team_name FROM Projects
        JOIN Teams USING(team_id) WHERE supervisor_id=?""",(session["user_id"],)).fetchall()
        result=page("supervisor.html",name=session["name"],rows=rows)
    else:
        rows=con.execute("""SELECT Projects.project_id,Projects.title,Teams.team_name FROM Projects
        JOIN Teams USING(team_id) WHERE Projects.status='Approved' AND Projects.supervisor_id IS NOT NULL""").fetchall()
        schedules=con.execute("""SELECT Defenses.*,Projects.title,Teams.team_name FROM Defenses
        JOIN Projects USING(project_id) JOIN Teams USING(team_id)""").fetchall()
        result=page("admin.html",name=session["name"],rows=rows,schedules=schedules)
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
