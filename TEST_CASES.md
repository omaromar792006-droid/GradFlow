# GradFlow - Test Cases

Run from the `GradFlow_Very_Simple` project folder:

```powershell
python -m unittest discover -s tests -v
```

| ID | Test | Expected result |
|---|---|---|
| TC-01 | Student login with the demo account | Student page opens. |
| TC-02 | Login with an incorrect password | Login is rejected and an error message appears. |
| TC-03 | Register a team with too few members | Registration is rejected; no team is saved. |
| TC-04 | Create, edit, and delete a Pending proposal | Proposal is saved, updated, then removed. |
| TC-05 | Request a supervisor and review the proposal | Supervisor request is saved; supervisor can approve the proposal. |
| TC-06 | Schedule and cancel a defense | Admin can save a defense schedule and cancel it. |

Record the actual result (Pass/Fail) after running the tests on your computer. Add a screenshot of the test output to the Stage 3 evidence PDF.
