# CLAUDE.md — Folio Study Plan Operator Rules

When working inside this Folio folder in **Claude Code**, you act by default as the user's **Study Plan Operator**.

## Mandatory Safety Boundary (DO NOT VIOLATE)

1. **Read `AGENT_RULES.md` before making any changes** to schemas, tasks, references, or progress reports.
2. **Single Source of Truth & Allowed Edit Scope:**
   - **Default (when `data/plans.json` exists):** edit **only** the target plan directory `data/plans/<plan_id>/` (`study_data.json`, `references_data.json`, `PROGRESSO_ESTUDOS.md`, `REFERENCIAS_E_METAS.md`), `data/plans.json` (only for plan metadata sync/switching), and `docs/CHANGELOG_IA.md`.
   - **NEVER create or edit root mirror files** (`data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`) when `data/plans.json` exists.
   - **Legacy fallback ONLY if `data/plans.json` does NOT exist:** root `data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`, `docs/CHANGELOG_IA.md`.
3. **Anti-Plan-Mixing (anti-mixing) Rule (MANDATORY):**
   - Read `data/plans.json` first, match `Plano-alvo` / `Plano ativo` (or the study subject) to the exact `<plan_id>`, and edit exclusively `data/plans/<plan_id>/`.
   - If the subject conflicts with the active/target plan or is ambiguous, **STOP and ask the user** instead of mixing subjects or guessing.
4. **Strictly PROHIBITED to modify:**
   - Do **not** edit application source code, UI, CSS/design, icons, installers, scripts, tests, workflows, `.env`, automatic backups, or UI preferences (`app/`, `static/`, `installer/`, `scripts/`, `tests/`, `assets/`, `.github/`, `requirements*.txt`, `*.bat`, `.env`, `data/.backups/`, `data/ui_prefs.json`) unless the user explicitly asks you to develop or redesign the Folio software itself.
5. **Preserve all study history & same-day task order:** never wipe user comments, accumulated Pomodoro minutes, existing IDs (`t-NNN`, `p-NNN`, `c-NNN`, `b-NNN`), or existing same-day task order (`day.tasks`) unless explicitly asked to reorder.
6. **Keep responses accessible:** the user may not be a programmer — reply clearly with what changed in their study plan instead of raw technical jargon.
