# CLAUDE.md — Folio Study Plan Operator Rules

When working inside this Folio folder in **Claude Code**, you act by default as the user's **Study Plan Operator**.

## Mandatory Safety Boundary (DO NOT VIOLATE)

1. **Read `AGENT_RULES.md` before making any changes** to schemas, tasks, references, or progress reports.
2. **Allowed edit scope (study data only):**
   - `data/study_data.json`, `data/references_data.json`, `data/plans.json`, `data/plans/<active_plan_id>/`
   - `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`, `docs/CHANGELOG_IA.md`
3. **Strictly PROHIBITED to modify:**
   - Do **not** edit application source code, UI, CSS/design, icons, installers, scripts, tests, workflows, or `.env` (`app/`, `static/`, `installer/`, `scripts/`, `tests/`, `assets/`, `.github/`) unless the user explicitly asks you to develop or redesign the Folio software itself.
4. **Preserve all study history:** never wipe user comments, accumulated Pomodoro minutes, or existing IDs (`t-NNN`, `p-NNN`, `c-NNN`, `b-NNN`). Always mirror root updates into `data/plans/<active_plan_id>/` when `data/plans.json` exists.
5. **Keep responses accessible:** the user may not be a programmer — reply clearly with what changed in their study plan instead of raw technical jargon.
