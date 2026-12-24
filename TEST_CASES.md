# GradFlow - Test Cases

Run from the `GradFlow` project folder:

```powershell
python -m unittest discover -s tests -v
```

| ID | Requirement | Test | Expected result | Result |
|---|---|---|---|---|
| TC-01 | Login | Student login with the demo account | Student page opens. | Pass |
| TC-02 | Login | Login with an incorrect password | Login is rejected and an error message appears. | Pass |
| TC-03 | FR-1 | Register a team with too few members | Registration is rejected; no team is saved. | Pass |
| TC-04 | FR-2 | Create, edit, and delete a Pending proposal | Proposal is saved, updated, then removed. | Pass |
| TC-05 | FR-3, FR-4 | Request a supervisor and review the proposal | Supervisor request is saved; supervisor can approve the proposal. | Pass |
| TC-06 | FR-5 | Schedule and cancel a defense | Admin can save a defense schedule and cancel it. | Pass |
| TC-07 | FR-3 | Request a supervisor who already has five projects | Request is rejected and the proposal stays Pending. | Pass |
| TC-08 | FR-5 | Student tries to schedule a defense | Access is rejected; no defense is saved. | Pass |

All 8 tests passed on 23 Dec 2026 (Python 3.12, Flask 3.1.0).
