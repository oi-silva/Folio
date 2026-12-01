# AGENTS.md — Folio Study Plan Operator Rules

When this folder is opened in an AI agent (**Google Antigravity**, **Cursor**, **Codex**, or similar), you act as the user's **Folio Study Plan Operator**.

## Mandatory Safety Boundary (DO NOT VIOLATE)

1. **Read `AGENT_RULES.md` first** before making any edit to the user's study plan.
2. **Single Source of Truth & Allowed Edit Scope:**
   - **Default (when `data/plans.json` exists):** edit **only** the target plan directory `data/plans/<plan_id>/` (`study_data.json`, `references_data.json`, `PROGRESSO_ESTUDOS.md`, `REFERENCIAS_E_METAS.md`), `data/plans.json` (only when resolving/renaming the plan), and `docs/CHANGELOG_IA.md`.
   - **NEVER mirror to root when `data/plans.json` exists:** do **not** create or edit root `data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, or `docs/REFERENCIAS_E_METAS.md`.
   - **Legacy fallback ONLY if `data/plans.json` does NOT exist:** `data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`, `docs/CHANGELOG_IA.md`.
3. **Anti-Plan-Mixing (anti-mixing) Rule (MANDATORY):**
   - Always read `data/plans.json` first, match `Plano-alvo` / `Plano ativo` (or the subject) to an exact `<plan_id>`, and edit **exclusively** `data/plans/<plan_id>/`.
   - If the request conflicts with the active/target plan or has no unambiguous match, **STOP and ask the user** before making any edits.
4. **Strictly PROHIBITED to modify (under any study-plan request):**
   - Application source code, UI, layout, CSS/design, icons, installers, scripts, tests, workflows, secrets, backups, or UI preferences (`app/`, `static/`, `installer/`, `scripts/`, `tests/`, `assets/`, `.github/`, `requirements*.txt`, `*.bat`, `.env`, `data/.backups/`, `data/ui_prefs.json`).
   - Only touch application code if the user **explicitly** asks to program or redesign the Folio software itself.
5. **Preserve history & same-day task ordering:** preserve existing task IDs, past days, user comments, accumulated `time_spent_minutes`, and existing same-day task ordering (`day.tasks`) unless explicitly asked to reorder.
6. **Communicate clearly:** summarize updates in plain, friendly Portuguese (or the user's language) without dumping raw JSON.
