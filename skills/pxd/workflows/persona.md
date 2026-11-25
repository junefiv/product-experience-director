# persona — personas and blind scenarios (V1)

1. Director gathers context: product brief or README, platform, any real research or analytics the user provides.
2. persona-researcher writes `personas/persona-profiles.json` and `personas/test-scenarios.json`. Validate both: `pxd.py validate <file> --schema persona|scenario`.
3. Director checks: personas differ in behaviour and decision rules; no scenario GOAL names a UI label or path; every success check is verifiable on this platform.
4. Copy the accepted set to `.pxd/personas/` (project level) so later runs reuse the same IDs and versions (Persona Consistency). Changing a persona bumps `version`.

Output: the two JSON files + `reports/personas.md` (table, one paragraph each, basis = hypothesis / data).
