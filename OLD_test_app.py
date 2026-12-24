"""Small unit/integration tests for the GradFlow coursework MVP.

Run from the project folder with:
    python -m unittest discover -s tests -v
"""
import importlib
import tempfile
import unittest
from pathlib import Path

# Import the existing application; its module creates the demo database once.
# Each test then uses a separate temporary SQLite database.
import app as gradflow
import database


class GradFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="gradflow_tests_")
        self.original_db = database.DB
        database.DB = Path(self.temp_dir.name) / "test_gradflow.db"
        gradflow.setup()
        gradflow.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        self.client = gradflow.app.test_client()

    def tearDown(self):
        # All application routes close their SQLite connections before returning.
        # Restore the normal database path before removing the temporary folder.
        database.DB = self.original_db
        self.client = None
        self.temp_dir.cleanup()

    def db_query(self, sql, params=()):
        con = gradflow.connect()
        try:
            return con.execute(sql, params).fetchall()
        finally:
            con.close()

    def login(self, email="student@gradflow.local", password="student123"):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def register_team(self):
        response = self.client.post(
            "/team",
            data={
                "team_name": "Test Team",
                "n1": "Member One", "e1": "member1@example.com",
                "n2": "Member Two", "e2": "member2@example.com",
                "n3": "Member Three", "e3": "member3@example.com",
                "n4": "", "e4": "",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Team registered", response.data)
        return self.db_query("SELECT team_id FROM Teams WHERE team_name=?", ("Test Team",))[0][0]

    def create_proposal(self):
        response = self.client.post(
            "/proposal",
            data={"title": "Test Project", "description": "A test proposal", "domain": "AI"},
            follow_redirects=True,
        )
        self.assertIn(b"Proposal submitted", response.data)
        return self.db_query("SELECT project_id FROM Projects WHERE title=?", ("Test Project",))[0][0]

    def test_01_student_login_succeeds(self):
        response = self.login()
        self.assertIn(b"Student page", response.data)

    def test_02_invalid_login_is_rejected(self):
        response = self.login(password="wrong-password")
        self.assertIn(b"Email or password is incorrect", response.data)
        self.assertNotIn(b"Student page", response.data)

    def test_03_team_registration_requires_three_other_members(self):
        self.login()
        response = self.client.post(
            "/team",
            data={"team_name": "Too Small", "n1": "Only One", "e1": "one@example.com",
                  "n2": "Two", "e2": "two@example.com"},
            follow_redirects=True,
        )
        self.assertIn(b"Add 3 or 4 members", response.data)
        self.assertEqual(self.db_query("SELECT * FROM Teams"), [])

    def test_04_student_can_create_edit_and_delete_pending_proposal(self):
        self.login()
        self.register_team()
        project_id = self.create_proposal()

        self.client.post(
            f"/proposal/{project_id}/edit",
            data={"title": "Updated Project", "description": "Updated description", "domain": "Data Science"},
            follow_redirects=True,
        )
        updated = self.db_query("SELECT title, description, domain FROM Projects WHERE project_id=?", (project_id,))[0]
        self.assertEqual(tuple(updated), ("Updated Project", "Updated description", "Data Science"))

        self.client.post(f"/proposal/{project_id}/delete", follow_redirects=True)
        self.assertEqual(self.db_query("SELECT * FROM Projects WHERE project_id=?", (project_id,)), [])

    def test_05_supervisor_can_review_requested_proposal(self):
        self.login()
        self.register_team()
        project_id = self.create_proposal()
        supervisor_id = self.db_query("SELECT user_id FROM Users WHERE role='Supervisor'")[0][0]

        self.client.post(f"/request/{project_id}", data={"supervisor_id": supervisor_id}, follow_redirects=True)
        status = self.db_query("SELECT status FROM Projects WHERE project_id=?", (project_id,))[0][0]
        self.assertEqual(status, "Supervisor Requested")

        self.client.get("/logout", follow_redirects=True)
        self.login("supervisor@gradflow.local", "super123")
        response = self.client.post(
            f"/review/{project_id}",
            data={"decision": "Approved", "comment": "Looks good"},
            follow_redirects=True,
        )
        self.assertIn(b"Review saved", response.data)
        reviewed = self.db_query("SELECT status, review_comment FROM Projects WHERE project_id=?", (project_id,))[0]
        self.assertEqual(tuple(reviewed), ("Approved", "Looks good"))

    def test_06_admin_can_schedule_and_cancel_defense(self):
        self.login()
        self.register_team()
        project_id = self.create_proposal()
        supervisor_id = self.db_query("SELECT user_id FROM Users WHERE role='Supervisor'")[0][0]
        self.client.post(f"/request/{project_id}", data={"supervisor_id": supervisor_id}, follow_redirects=True)

        self.client.get("/logout", follow_redirects=True)
        self.login("supervisor@gradflow.local", "super123")
        self.client.post(f"/review/{project_id}", data={"decision": "Approved", "comment": "OK"}, follow_redirects=True)

        self.client.get("/logout", follow_redirects=True)
        self.login("admin@gradflow.local", "admin123")
        response = self.client.post(
            "/defense",
            data={"project_id": project_id, "date": "2026-12-20", "time": "10:00", "room": "Room 1"},
            follow_redirects=True,
        )
        self.assertIn(b"Defense schedule saved", response.data)
        defense_id = self.db_query("SELECT defense_id FROM Defenses WHERE project_id=?", (project_id,))[0][0]

        self.client.post(f"/defense/{defense_id}/delete", follow_redirects=True)
        self.assertEqual(self.db_query("SELECT * FROM Defenses WHERE defense_id=?", (defense_id,)), [])

    def test_07_supervisor_cannot_have_more_than_five_projects(self):
        self.login()
        self.register_team()
        project_id = self.create_proposal()
        supervisor_id = self.db_query("SELECT user_id FROM Users WHERE role='Supervisor'")[0][0]
        student_id = self.db_query("SELECT user_id FROM Users WHERE email='student@gradflow.local'")[0][0]

        # Give the supervisor five projects first.
        con = gradflow.connect()
        for i in range(5):
            cur = con.execute("INSERT INTO Teams(team_name, leader_id) VALUES(?,?)", (f"Team {i}", student_id))
            con.execute(
                "INSERT INTO Projects(team_id, title, description, domain, supervisor_id, status) VALUES(?,?,?,?,?,?)",
                (cur.lastrowid, f"Project {i}", "Test", "AI", supervisor_id, "Approved"),
            )
        con.commit()
        con.close()

        response = self.client.post(f"/request/{project_id}", data={"supervisor_id": supervisor_id}, follow_redirects=True)
        self.assertIn(b"This supervisor already has five teams", response.data)
        project = self.db_query("SELECT supervisor_id, status FROM Projects WHERE project_id=?", (project_id,))[0]
        self.assertEqual(tuple(project), (None, "Pending"))

    def test_08_student_cannot_schedule_defense(self):
        self.login()
        response = self.client.post(
            "/defense",
            data={"project_id": 1, "date": "2026-12-20", "time": "10:00", "room": "Room 1"},
            follow_redirects=True,
        )
        self.assertIn(b"You do not have permission for this page", response.data)
        self.assertEqual(self.db_query("SELECT * FROM Defenses"), [])


if __name__ == "__main__":
    unittest.main()
