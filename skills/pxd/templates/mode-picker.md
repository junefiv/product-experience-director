# Mode picker

Use this when the user did not type a mode name. Nothing runs before they have picked: no `init-run`, no agents, no browser.

## 1. Look first (a few seconds, read only)

- The target: typed by the user, or inferred from the project.
- Finished runs in `.pxd/runs/` for this target. `regression` needs one. `compare` needs 2-3 designs, versions or runs, or `design` picked with it.
- The language of the user's message. Write every question, label and description in it. Keep the mode name in the label so the user learns it, for example `audit · 종합 검수`.

## 2. Ask which modes

Call `AskUserQuestion` once with the four questions below, **all with `multiSelect: true`**. One question holds at most four options, so the 14 modes are split into groups. The user may pick from several groups.

- Say in every question that picking nothing in that group is fine ("skip" or "none" under Other counts as nothing).
- Say in the first question what will be tested (the target), so a wrong guess can be corrected.
- If the user's words point to a mode ("check the design" → `ui`), put it first in its group and end its label with "(Recommended)". Otherwise recommend `audit`. Recommend one mode only, and never treat the recommendation as an answer.
- Each description says what the user gets and what it costs. Use the text below, translated.
- If `regression` or `compare` has nothing to work on, say so in its description.

| Question (header) | Option | Description |
|---|---|---|
| **1. Check the app** (Check) | `audit` | All-round check: AI testers, UI measurement and a score with a release verdict. The best first run. No code changes. |
| | `ui` | Looks only: contrast, button sizes, overflow and a design review, measured on screen. The fastest. |
| | `ux` | Ease of use: where testers get stuck, plus a check of menus and wording. |
| | `cx` | The whole customer journey: how long until the app feels useful, trust, reasons to leave or return. |
| **2. Users and market** (Users) | `simulate` | AI testers try real goals and say where they gave up. No expert review. |
| | `persona` | Only writes the test users and tasks, to reuse later. Tests nothing yet. |
| | `benchmark` | The same testers and goals on 2-3 competitors, side by side. |
| | `discover` | Product value, customer needs and alternatives, from web research with sources. |
| **3. Improve** (Improve) | `plan` | Turns findings into a prioritised plan: flows, features and screen specs. |
| | `design` | Builds clickable A/B/C prototypes and tests them again. Your app's code stays as it is. |
| | `compare` | Puts 2-3 designs or versions through the same test and picks one winner. |
| | `improve` | Finds, plans, designs and fixes in code. Edits code on a separate branch, only after you approve. |
| **4. Everything, or again** (Full/again) | `full` | Every step from research to design. Takes the longest and uses the most tokens. Code only after you approve. |
| | `regression` | Repeats an earlier run to see what is fixed, what remains and what broke. |

Nothing picked in any group: ask once whether to run `audit` or stop. Do not start on your own.

If `AskUserQuestion` is not available, print the same table as a numbered list, ask the user to reply with one or more numbers or names, and end your turn.

## 3. Combine the picks into one run

Order: `discover` → `persona` → `simulate` → `ux` → `ui` → `cx` → `audit` → `benchmark` → `plan` → `design` → `compare` → `improve`.

- Do each step once. Personas, scenarios, tester runs and measurements are shared by every picked mode.
- A wider mode covers the narrower ones: `full` covers all but `regression`; `improve` covers `audit`, `plan` and `design`; `audit` covers `persona`, `simulate` and `ui`, and also `ux` and `cx` at standard and deep. With a quick `audit`, still do the extra steps of `ux` (walkthrough, menu check) or `cx` if they were picked.
- One run directory: `init-run --mode <widest>,<other picks>`. Write each picked mode's report into it.
- `regression` is a separate run with `--baseline`, done first, because it judges the app as it is now.
- `full` or `improve` picked: their approval step before any code change still applies. Picking a mode is not that approval.

## 4. Ask for the depth and the go-ahead

Skip this if the user typed `--depth` and the plan stays within the go-ahead limits of SKILL.md section 1.

Show the order of work in at most 5 lines, including modes that were merged into a wider one. Then call `AskUserQuestion` with **one single-choice question** (depth levels exclude each other). Put the estimated number of tester runs for these picks in each description: personas × tasks × runs, times the number of products for `benchmark` and of alternatives for `design` and `compare`.

- `quick`: 3 test users, once each. About 6-9 tester runs for one check. A first impression. Recommend this for a first run.
- `standard`: 4-5 test users, core tasks 3 times. About 36-75 tester runs. Tells one-off trouble from a pattern.
- `deep`: 6 or more test users, every task 3 times. The most thorough and the most expensive.

The answer is the go-ahead for that amount of testing. If the picks need no testers (`persona`, `plan`, `ui`), leave the counts out.
