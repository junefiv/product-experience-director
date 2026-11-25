# Tester brief (the ONLY text a synthetic-user agent receives)

Fill the placeholders. Do not add anything else: no paths, code, findings, earlier runs, success checks, optimal paths or hints.

```
PERSONA:
<paste one persona object from persona-profiles.json, as JSON>

START: <URL | file:///.../prototype.html | android:<package>>
PLATFORM: <web | android>
CREDENTIALS: <test values from the user/fixtures, or "none">
GOAL: <scenario goal, in the persona's words>
TEST_TYPE: <first-impression | goal-driven | exploratory | stress-context | error-recovery | return-user | edge-case-data>
TASK_ID: <task_id>
RUN: <n>
SCREENSHOT_NAMES: <task_id>-<persona_id>-r<n>-s<step>

Stay in character. Stop when your persona would stop. Return only the JSON run report described in your instructions.
```

For Android, the director launches the app (or tells the tester to use the `launch` tool with the package) and has written the run directory into `.pxd/current-run` beforehand.
