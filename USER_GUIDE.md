# GradFlow - Quick User Guide

First run the app (see `README.md`), then open http://127.0.0.1:5000

## Roles

| Role | What they can do |
|---|---|
| Student | Register a team, send a proposal, request a supervisor |
| Supervisor | Review the proposals sent to them |
| Admin | Schedule or cancel a defense |

## Login
1. Write your email and password.
2. Click **Login**. The page for your role opens.
3. Click **Logout** when you finish.

The demo accounts are in `README.md`.

## Student
1. **Register a team:** write the team name and the name and email of 3 or 4 members. Click **Register team**.
2. **Send a proposal:** write the title, description and domain. Click **Submit proposal**.
3. **Edit or delete:** change the proposal and click **Update proposal**, or click **Delete proposal**. This works only when the status is Pending.
4. **Request a supervisor:** choose a supervisor from the list and click **Request supervisor**.
5. You can see the proposal status on the same page.

## Supervisor
1. Open the page to see the proposals sent to you.
2. Choose a decision and write a comment if you want.
3. Click **Save decision**.

## Admin
1. Choose an approved project.
2. Choose the date and time and write the room.
3. Click **Save schedule**. It appears under **Current schedules**.
4. To cancel a defense, click **Cancel** next to it.

## Success messages

| Message | Meaning |
|---|---|
| Team registered. | The team was saved. |
| Proposal submitted. | The proposal was saved. |
| Supervisor request sent. | The supervisor can now see the proposal. |
| Review saved. | The decision was saved. |
| Defense schedule saved. | The defense date was saved. |
| Defense cancelled. | The defense was removed. |

## Error messages

| Message | What to do |
|---|---|
| Email or password is incorrect. | Check the email and password and try again. |
| You do not have permission for this page. | Login with the correct role. |
| Enter both name and email for each member. | Fill the missing name or email. |
| Add 3 or 4 members; including you, the team must have 4–5 students. | Add more members. |
| A member email may already exist. | Use a different email for the member. |
| Your team already has a proposal. | Each team can have one proposal only. |
| This supervisor already has five teams. | Choose another supervisor. |
| Only approved projects with a supervisor can be scheduled. | Wait until the supervisor approves the project. |
