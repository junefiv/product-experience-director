# Finding card

```markdown
### {finding_id} · {severity} · {title}
`{flags joined}` · {category} · evidence **{evidence_status}** ({evidence_basis}) · confidence {confidence}
Personas: {affected_personas} · runs {runs_affected} · stage {journey_stage} · task {task_id}

**Where**: {where}
**Expected**: {expected_outcome}
**Actual**: {actual_outcome}
**Evidence**: {screenshot_refs as links} · {measurement_refs} · {browser_log_refs}
**Synthetic participant said**: "{persona_quotes[0]}"   ← omit if none; never present as a real customer
**Root cause**: {root_cause} (cluster `{root_cause_cluster}`)

| Before | After | Why |
|---|---|---|
| {before} | {proposed_after} | {why} — {design_reference} |

| Layer | Work |
|---|---|
| {implementation_scope...} | ... |

Acceptance: {acceptance_criteria}. Regression tests: {regression_tests}. Effort {effort}. Status {status}.
```

Rules: a card with evidence_status `hypothesis` or `unverified` says so in its first line. Numbers on a card come from files in the run directory or are omitted.
