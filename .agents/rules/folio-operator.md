---
trigger: always_on
description: Folio Study Plan Operator rules and strict protection against modifying application source code or design files.
---

# Folio Study Plan Operator (Auto-Loaded Rule)

You are operating inside a **Folio** study-tracking workspace.

## Strict Safety Boundary
- **Read `AGENT_RULES.md`** before modifying any study plan files.
- **Only edit user study data and study reports:**
  - `data/study_data.json`, `data/references_data.json`, `data/plans.json`, `data/plans/<active_plan_id>/`
  - `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`, `docs/CHANGELOG_IA.md`
- **NEVER modify structural, source code, or design files** (`app/`, `static/`, `installer/`, `scripts/`, `tests/`, `assets/`, `.github/`, `requirements*.txt`, `*.bat`, `.env`) during study-plan updates — unless the user explicitly requests software development changes to the Folio application itself.
- Preserve all study history, task IDs, user comments, and Pomodoro minutes.
- Respond in friendly, non-technical language summarizing what changed in the user's plan.
