---
trigger: always_on
description: Folio Study Plan Operator rules and strict protection against modifying application source code, backups, or design files.
---

# Folio Study Plan Operator (Auto-Loaded Rule)

You are operating inside a **Folio** study-tracking workspace.

## Strict Safety Boundary
- **Read `AGENT_RULES.md`** before modifying any study plan files.
- **Single Source of Truth (`data/plans.json` active):**
  - **Anti-Plan-Mixing (anti-mixing):** read `data/plans.json` first and resolve the exact `<plan_id>` via `Plano-alvo` / `Plano ativo` or subject match. If there is any subject conflict or ambiguity, **STOP and ask the user** before editing.
  - Edit **exclusively** `data/plans/<plan_id>/` (`study_data.json`, `references_data.json`, `PROGRESSO_ESTUDOS.md`, `REFERENCIAS_E_METAS.md`), `data/plans.json` (metadata sync only), and `docs/CHANGELOG_IA.md`.
  - **NEVER** create or update root mirror files (`data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`) when `data/plans.json` exists (use root paths only as legacy fallback if `data/plans.json` does not exist).
- **NEVER modify structural, source code, backup, preference, or design files** (`app/`, `static/`, `installer/`, `scripts/`, `tests/`, `assets/`, `.github/`, `requirements*.txt`, `*.bat`, `.env`, `data/.backups/`, `data/ui_prefs.json`) during study-plan updates — unless the user explicitly requests software development changes to the Folio application itself.
- Preserve all study history, task IDs, user comments, Pomodoro minutes, and existing same-day task ordering (`day.tasks`) unless explicitly asked to reorder.
- Respond in friendly, non-technical language summarizing what changed in the user's plan.
