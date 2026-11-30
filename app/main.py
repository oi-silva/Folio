"""FastAPI server for the AI-Guided Study Tracker."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.md_generator import (
    DEFAULT_GEMINI_MODEL,
    PLACEHOLDER_API_KEY,
    PROVIDER_ENV_KEYS,
    PROVIDER_MODEL_ENV_KEYS,
    MarkdownGenerationError,
    MissingApiKeyError,
    generate_progress_markdown,
    resolve_provider_config,
)
from app.models import (
    ActivatePlanRequest,
    AgentProvider,
    ApiKeyStatus,
    ApiKeyUpdateRequest,
    CreatePlanRequest,
    OpenAgentRequest,
    PlansIndex,
    PlanSummary,
    ReferencesData,
    StudyData,
    SummaryProvider,
    UiPreferences,
    UpdatePlanRequest,
)
from app.starter_template import (
    build_starter_progress_md,
    build_starter_references_data,
    build_starter_references_md,
    build_starter_study_data,
)

# Resolve writable app data root vs read-only PyInstaller bundle root
if getattr(sys, "frozen", False):
    _env_workspace = os.getenv("FOLIO_DATA_DIR", "").strip()
    BASE_DIR = (
        Path(_env_workspace).resolve()
        if _env_workspace
        else Path(sys.executable).resolve().parent
    )
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = BASE_DIR

DATA_FILE = BASE_DIR / "data" / "study_data.json"
REFERENCES_FILE = BASE_DIR / "data" / "references_data.json"
UI_PREFS_FILE = BASE_DIR / "data" / "ui_prefs.json"
PLANS_INDEX_FILE = BASE_DIR / "data" / "plans.json"
PLANS_DIR = BASE_DIR / "data" / "plans"
PROGRESS_MD_FILE = BASE_DIR / "docs" / "PROGRESSO_ESTUDOS.md"
REFERENCES_MD_FILE = BASE_DIR / "docs" / "REFERENCIAS_E_METAS.md"
NOTEBOOKLM_GUIDE_FILE = BASE_DIR / "docs" / "GUIA_NOTEBOOKLM.md"
AGENT_RULES_FILE = BASE_DIR / "AGENT_RULES.md"
STATIC_DIR = BUNDLE_DIR / "static"
ENV_FILE = BASE_DIR / ".env"

# Serialize concurrent local writes to prevent interleaved file replacements
_WRITE_LOCK = threading.Lock()
_WINDOW_THEME_CALLBACK: Callable[[str, str, bool], None] | None = None


def register_window_theme_callback(callback: Callable[[str, str, bool], None]) -> None:
    """Allow the native desktop shell to receive live palette/mode updates from the frontend."""
    global _WINDOW_THEME_CALLBACK
    _WINDOW_THEME_CALLBACK = callback

app = FastAPI(title="Folio — Plano de Estudos", version="1.1.0")


@app.middleware("http")
async def disable_local_asset_cache(request, call_next):
    """Prevent Edge WebView2 from serving stale local HTML/CSS/JS across updates."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def bootstrap_frozen_workspace() -> None:
    """When running as a standalone .exe, seed starter data and AI docs next to Folio.exe on first run."""
    if not getattr(sys, "frozen", False):
        return

    (BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "docs").mkdir(parents=True, exist_ok=True)

    # Copy governance, safety rules & guide docs next to Folio.exe so AI agents read them automatically
    for rel in (
        "AGENT_RULES.md",
        "AGENTS.md",
        "CLAUDE.md",
        ".agents/rules/folio-operator.md",
        "docs/GUIA_NOTEBOOKLM.md",
        "docs/TUTORIAL.md",
    ):
        bundled = BUNDLE_DIR / rel
        target = BASE_DIR / rel
        if bundled.exists() and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(bundled, target)

    if not DATA_FILE.exists():
        study_payload = build_starter_study_data("Plano de Estudos")
        atomic_write_text(
            DATA_FILE, json.dumps(study_payload, ensure_ascii=False, indent=2) + "\n"
        )
    if not REFERENCES_FILE.exists():
        refs_payload = build_starter_references_data()
        atomic_write_text(
            REFERENCES_FILE, json.dumps(refs_payload, ensure_ascii=False, indent=2) + "\n"
        )
        if not REFERENCES_MD_FILE.exists():
            atomic_write_text(REFERENCES_MD_FILE, build_starter_references_md(refs_payload))
    if not PROGRESS_MD_FILE.exists():
        atomic_write_text(PROGRESS_MD_FILE, build_starter_progress_md("Plano de Estudos"))

    changelog_file = BASE_DIR / "docs" / "CHANGELOG_IA.md"
    if not changelog_file.exists():
        atomic_write_text(
            changelog_file,
            "# Changelog da IA — Folio\n\n## Inicialização\n"
            "- **Ação:** Inicialização automática do plano modelo pelo Folio.exe.\n"
            "- **Motivo:** Primeira execução do aplicativo standalone.\n",
        )


def atomic_write_text(target: Path, content: str) -> None:
    """Atomically write UTF-8 text to target using a same-directory temp file and os.replace."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None

    with _WRITE_LOCK:
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=target.parent,
                prefix=f".{target.name}_",
                suffix=".tmp",
                delete=False,
            ) as tmp_file:
                tmp_file.write(content)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
                tmp_path = Path(tmp_file.name)

            os.replace(tmp_path, target)
            tmp_path = None
        finally:
            # Clean up orphan temp file if an error occurred before os.replace
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)


bootstrap_frozen_workspace()


def load_study_data() -> StudyData:
    """Read and validate data/study_data.json."""
    if not DATA_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Arquivo data/study_data.json não encontrado.",
        )

    try:
        raw_payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return StudyData.model_validate(raw_payload)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao carregar data/study_data.json: {exc}",
        ) from exc


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    """Serve the single-page vanilla frontend."""
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Arquivo static/index.html não encontrado.")
    return FileResponse(index_file)


@app.get("/sw.js", include_in_schema=False)
def serve_service_worker() -> FileResponse:
    """Serve the minimal PWA Service Worker at root scope."""
    sw_file = STATIC_DIR / "sw.js"
    if not sw_file.exists():
        raise HTTPException(status_code=404, detail="Arquivo static/sw.js não encontrado.")
    return FileResponse(sw_file, media_type="application/javascript")


def _open_directory_in_os(directory: Path) -> None:
    """Open a local directory in the host OS file manager (Windows Explorer / macOS / Linux)."""
    resolved = str(directory.resolve())
    if sys.platform == "win32":
        os.startfile(resolved)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", resolved])
    else:
        subprocess.Popen(["xdg-open", resolved])


AGENT_META: dict[str, dict[str, str]] = {
    "antigravity": {
        "label": "Google Antigravity",
        "install_url": "https://antigravity.google",
    },
    "claude": {
        "label": "Claude Code",
        "install_url": "https://docs.anthropic.com/en/docs/claude-code",
    },
    "cursor": {
        "label": "Cursor",
        "install_url": "https://cursor.com",
    },
    "codex": {
        "label": "Codex (OpenAI)",
        "install_url": "https://github.com/openai/codex",
    },
}


def _build_cli_terminal_command(binary: str, workspace: Path) -> tuple[list[str], bool]:
    """Build a platform-appropriate command to open a CLI agent inside workspace."""
    resolved = str(workspace.resolve())
    if sys.platform == "win32":
        wt_bin = shutil.which("wt")
        if wt_bin:
            return ([wt_bin, "-d", resolved, binary], False)
        return (["cmd.exe", "/k", f'cd /d "{resolved}" && "{binary}"'], True)
    if sys.platform == "darwin":
        script = f'tell application "Terminal" to do script "cd \\"{resolved}\\" && \\"{binary}\\""'
        return (["osascript", "-e", script], False)
    for term_cmd in (
        ("x-terminal-emulator", ["-e", binary]),
        ("gnome-terminal", ["--working-directory", resolved, "--", binary]),
        ("konsole", ["--workdir", resolved, "-e", binary]),
        ("xterm", ["-e", binary]),
    ):
        term_bin = shutil.which(term_cmd[0])
        if term_bin:
            return ([term_bin, *term_cmd[1]], False)
    return ([binary], False)


def _find_agent_command(agent: str, workspace: Path) -> tuple[str, list[str], bool] | None:
    """Locate the requested AI coding agent (visual app preferred when available) or return None."""
    resolved = str(workspace.resolve())

    if agent == "antigravity":
        gui_candidates: list[str | Path] = ["antigravity"]
        if sys.platform == "win32":
            local_app = Path(os.environ.get("LOCALAPPDATA", ""))
            prog_files = Path(os.environ.get("ProgramFiles", ""))
            gui_candidates.extend(
                [
                    local_app / "Programs" / "Antigravity" / "Antigravity.exe",
                    local_app / "Programs" / "antigravity" / "Antigravity.exe",
                    prog_files / "Antigravity" / "Antigravity.exe",
                ]
            )
        elif sys.platform == "darwin" and Path("/Applications/Antigravity.app").exists():
            return ("Google Antigravity", ["open", "-a", "Antigravity", resolved], False)

        for candidate in gui_candidates:
            found = (
                shutil.which(candidate)
                if isinstance(candidate, str)
                else (str(candidate) if candidate.exists() else None)
            )
            if found:
                return ("Google Antigravity", [found, resolved], False)

        agy_bin = shutil.which("agy")
        if agy_bin:
            argv, needs_console = _build_cli_terminal_command(agy_bin, workspace)
            return ("Antigravity CLI (agy)", argv, needs_console)
        return None

    if agent == "cursor":
        if sys.platform == "darwin" and Path("/Applications/Cursor.app").exists():
            return ("Cursor", ["open", "-a", "Cursor", resolved], False)
        cursor_candidates: list[str | Path] = ["cursor"]
        if sys.platform == "win32":
            local_app = Path(os.environ.get("LOCALAPPDATA", ""))
            cursor_candidates.append(local_app / "Programs" / "cursor" / "Cursor.exe")
        for candidate in cursor_candidates:
            found = (
                shutil.which(candidate)
                if isinstance(candidate, str)
                else (str(candidate) if candidate.exists() else None)
            )
            if found:
                return ("Cursor", [found, resolved], False)
        return None

    if agent == "claude":
        claude_bin = shutil.which("claude")
        if claude_bin:
            argv, needs_console = _build_cli_terminal_command(claude_bin, workspace)
            return ("Claude Code", argv, needs_console)
        return None

    if agent == "codex":
        codex_bin = shutil.which("codex")
        if codex_bin:
            argv, needs_console = _build_cli_terminal_command(codex_bin, workspace)
            return ("Codex (OpenAI)", argv, needs_console)
        return None

    return None


def _launch_agent_process(argv: list[str], workspace: Path, needs_console: bool) -> None:
    """Spawn the detected AI agent detached from the FastAPI server process."""
    kwargs: dict[str, object] = {"cwd": str(workspace.resolve())}
    if sys.platform == "win32" and needs_console:
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    subprocess.Popen(argv, **kwargs)  # type: ignore[arg-type]


@app.post("/api/open-project-folder")
def open_project_folder() -> dict[str, str]:
    """Open the Folio project directory in the OS file explorer."""
    try:
        _open_directory_in_os(BASE_DIR)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Não foi possível abrir a pasta do projeto: {exc}",
        ) from exc
    return {"status": "ok", "path": str(BASE_DIR)}


@app.post("/api/open-agent")
def open_agent_in_os(payload: OpenAgentRequest | None = None) -> dict[str, str]:
    """Launch the user's preferred local AI agent pointing to the Folio workspace."""
    agent_key: AgentProvider = (
        payload.agent
        if (payload is not None and payload.agent is not None)
        else get_ui_preferences().preferred_agent
    )
    meta = AGENT_META.get(agent_key, AGENT_META["antigravity"])
    detected = _find_agent_command(agent_key, BASE_DIR)
    if detected is None:
        return {
            "status": "not_found",
            "agent": agent_key,
            "label": meta["label"],
            "path": str(BASE_DIR),
            "install_url": meta["install_url"],
        }

    tool_label, argv, needs_console = detected
    try:
        _launch_agent_process(argv, BASE_DIR, needs_console)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Não foi possível abrir {tool_label}: {exc}",
        ) from exc

    return {
        "status": "opened",
        "agent": agent_key,
        "tool": tool_label,
        "label": meta["label"],
        "path": str(BASE_DIR),
    }


@app.post("/api/open-antigravity")
def open_antigravity_alias() -> dict[str, str]:
    """Convenience alias to open Google Antigravity in the Folio workspace."""
    return open_agent_in_os(OpenAgentRequest(agent="antigravity"))


@app.post("/api/desktop/window-theme")
def update_desktop_window_theme(payload: dict[str, object]) -> dict[str, str]:
    """Sync the native Windows 11 title bar colors with the active UI palette and light/dark mode."""
    if _WINDOW_THEME_CALLBACK is not None:
        bg = str(payload.get("bg", "#fdf1ee"))
        text = str(payload.get("text", "#230b04"))
        dark = bool(payload.get("dark", False))
        _WINDOW_THEME_CALLBACK(bg, text, dark)
    return {"status": "ok"}


@app.get("/api/data-version")
def get_data_version() -> dict[str, str]:
    """Return a lightweight fingerprint of data files and the active workspace path."""
    parts: list[str] = []
    for path in (DATA_FILE, REFERENCES_FILE, PLANS_INDEX_FILE, PROGRESS_MD_FILE):
        if path.exists():
            stat = path.stat()
            parts.append(f"{path.name}:{stat.st_mtime_ns}:{stat.st_size}")
        else:
            parts.append(f"{path.name}:missing")
    return {"version": "|".join(parts), "workspace_path": str(BASE_DIR)}


@app.get("/api/data", response_model=StudyData)
def get_study_data() -> StudyData:
    """Return the validated contents of data/study_data.json."""
    return load_study_data()


@app.post("/api/data", response_model=StudyData)
def save_study_data(payload: StudyData) -> StudyData:
    """Validate and atomically overwrite data/study_data.json and mirror to the active plan."""
    # Stamp last_updated with current local ISO 8601 time on every save
    payload.meta.last_updated = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    serialized = json.dumps(payload.model_dump(), ensure_ascii=False, indent=2) + "\n"
    atomic_write_text(DATA_FILE, serialized)
    _mirror_active_plan_file("study_data.json", serialized)

    # Keep active plan name in plans.json synchronized with inline header title edits
    if PLANS_INDEX_FILE.exists():
        try:
            index = PlansIndex.model_validate_json(PLANS_INDEX_FILE.read_text(encoding="utf-8"))
            active_plan = next((p for p in index.plans if p.id == index.active_plan_id), None)
            if active_plan is not None and active_plan.name != payload.meta.project_name:
                active_plan.name = payload.meta.project_name
                _save_plans_index(index)
        except Exception:
            pass

    return payload


def render_references_markdown(refs: ReferencesData) -> str:
    """Render docs/REFERENCIAS_E_METAS.md from structured references_data.json."""
    status_pt = {"not_started": "não iniciado", "reading": "lendo", "read": "lido"}
    lines = [
        "# Referências, Critérios e Metas",
        f"*Última atualização: {datetime.now().strftime('%Y-%m-%d')}*",
        "",
        "## 1. Leituras (Papers)",
        "",
        "| # | Referência | Status |",
        "|---|---|---|",
    ]
    for idx, paper in enumerate(refs.papers, start=1):
        opt_suffix = " *(opcional)*" if paper.optional else ""
        lines.append(f"| {idx} | {paper.title}{opt_suffix} | `{status_pt[paper.status]}` |")

    lines.extend(["", "## 2. Critérios de Sucesso", ""])
    for item in refs.criteria:
        mark = "x" if item.done else " "
        lines.append(f"- [{mark}] {item.title}")

    lines.extend(["", f"## 3. {refs.book_title}", ""])
    for chapter in refs.book_chapters:
        mark = "x" if chapter.done else " "
        lines.append(f"- [{mark}] {chapter.title}")

    lines.extend(
        [
            "",
            "## 4. Diário de Dúvidas & Notas Estratégicas",
            "",
            "### Diário de Dúvidas",
            refs.doubts.strip() or "_Nenhuma dúvida registrada._",
            "",
            "### Pergunta Central / Objetivo do Ciclo",
            refs.decision_question.strip() or "_A definir._",
            "",
            "### Decisões, Hipóteses ou Comparações-Chave",
            refs.decision_families.strip() or "_A definir._",
            "",
        ]
    )
    return "\n".join(lines)


@app.get("/api/references", response_model=ReferencesData)
def get_references_data() -> ReferencesData:
    """Return validated companion references (papers, criteria, book chapters, doubts)."""
    if not REFERENCES_FILE.exists():
        return ReferencesData()
    try:
        raw_payload = json.loads(REFERENCES_FILE.read_text(encoding="utf-8"))
        return ReferencesData.model_validate(raw_payload)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao carregar data/references_data.json: {exc}",
        ) from exc


@app.post("/api/references", response_model=ReferencesData)
def save_references_data(payload: ReferencesData) -> ReferencesData:
    """Validate and atomically save data/references_data.json and docs/REFERENCIAS_E_METAS.md."""
    serialized = json.dumps(payload.model_dump(), ensure_ascii=False, indent=2) + "\n"
    rendered_md = render_references_markdown(payload)
    atomic_write_text(REFERENCES_FILE, serialized)
    atomic_write_text(REFERENCES_MD_FILE, rendered_md)
    _mirror_active_plan_file("references_data.json", serialized)
    _mirror_active_plan_file("REFERENCIAS_E_METAS.md", rendered_md)
    return payload


# ---------------------------------------------------------------------------
# Multi-plan management (mirrors active plan to root data/ & docs/ for AGENT_RULES.md)
# ---------------------------------------------------------------------------


def _plan_folder(plan_id: str) -> Path:
    """Return the storage directory for a given plan ID."""
    return PLANS_DIR / plan_id


def _sync_root_to_plan(plan_id: str) -> None:
    """Flush root active files into the specified plan folder so external edits are preserved."""
    folder = _plan_folder(plan_id)
    folder.mkdir(parents=True, exist_ok=True)
    pairs = [
        (DATA_FILE, folder / "study_data.json"),
        (REFERENCES_FILE, folder / "references_data.json"),
        (PROGRESS_MD_FILE, folder / "PROGRESSO_ESTUDOS.md"),
        (REFERENCES_MD_FILE, folder / "REFERENCIAS_E_METAS.md"),
    ]
    for src, dst in pairs:
        if src.exists():
            atomic_write_text(dst, src.read_text(encoding="utf-8"))


def _sync_plan_to_root(plan_id: str) -> None:
    """Load the specified plan folder into root active files used by UI and Antigravity."""
    folder = _plan_folder(plan_id)
    pairs = [
        (folder / "study_data.json", DATA_FILE),
        (folder / "references_data.json", REFERENCES_FILE),
        (folder / "PROGRESSO_ESTUDOS.md", PROGRESS_MD_FILE),
        (folder / "REFERENCIAS_E_METAS.md", REFERENCES_MD_FILE),
    ]
    for src, dst in pairs:
        if src.exists():
            atomic_write_text(dst, src.read_text(encoding="utf-8"))


def _mirror_active_plan_file(filename: str, content: str) -> None:
    """Mirror a root file write into the currently active plan directory when plans.json exists."""
    if not PLANS_INDEX_FILE.exists():
        return
    try:
        index = PlansIndex.model_validate_json(PLANS_INDEX_FILE.read_text(encoding="utf-8"))
        target = _plan_folder(index.active_plan_id) / filename
        atomic_write_text(target, content)
    except Exception:
        pass


def _infer_initial_plan_name() -> str:
    """Infer a friendly label for Plan 1 when auto-migrating an existing single-plan repo."""
    if DATA_FILE.exists():
        try:
            parsed = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            name = parsed.get("meta", {}).get("project_name", "").strip()
            if name:
                return name
        except Exception:
            pass
    return "Plano Principal"


def ensure_plans_index() -> PlansIndex:
    """Load data/plans.json, auto-bootstrapping Plan 1 from existing files on first use."""
    if PLANS_INDEX_FILE.exists():
        raw = json.loads(PLANS_INDEX_FILE.read_text(encoding="utf-8"))
        return PlansIndex.model_validate(raw)

    plan_id = "plan-001"
    _sync_root_to_plan(plan_id)
    index = PlansIndex(
        active_plan_id=plan_id,
        plans=[
            PlanSummary(
                id=plan_id,
                name=_infer_initial_plan_name(),
                subtitle="Plano de Estudos integrado ao NotebookLM",
                created_at=datetime.now().strftime("%Y-%m-%d"),
            )
        ],
    )
    atomic_write_text(
        PLANS_INDEX_FILE,
        json.dumps(index.model_dump(), ensure_ascii=False, indent=2) + "\n",
    )
    return index


def _save_plans_index(index: PlansIndex) -> None:
    """Atomically write data/plans.json."""
    atomic_write_text(
        PLANS_INDEX_FILE,
        json.dumps(index.model_dump(), ensure_ascii=False, indent=2) + "\n",
    )


def _next_plan_id(index: PlansIndex) -> str:
    """Generate the next sequential plan-NNN identifier."""
    max_num = 0
    for plan in index.plans:
        match = re.match(r"^plan-(\d+)$", plan.id)
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"plan-{max_num + 1:03d}"


@app.get("/api/plans", response_model=PlansIndex)
def get_plans() -> PlansIndex:
    """List all study plans and identify the active plan."""
    return ensure_plans_index()


@app.post("/api/plans", response_model=PlansIndex)
def create_plan(payload: CreatePlanRequest) -> PlansIndex:
    """Create a new isolated study plan and immediately activate it."""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="O nome do plano não pode estar vazio.")

    index = ensure_plans_index()
    # Flush any edits on the current active plan before switching
    _sync_root_to_plan(index.active_plan_id)

    new_id = _next_plan_id(index)
    folder = _plan_folder(new_id)
    folder.mkdir(parents=True, exist_ok=True)

    now = datetime.now()
    today_iso = now.strftime("%Y-%m-%d")

    if payload.starter_template:
        study_payload = build_starter_study_data(project_name=name)
        refs_payload = build_starter_references_data()
        progress_md = build_starter_progress_md(project_name=name)
    else:
        study_payload = {
            "meta": {
                "project_name": name,
                "last_updated": now.strftime("%Y-%m-%dT%H:%M:%S"),
                "pomodoro_minutes": 25,
            },
            "days": [
                {
                    "date": today_iso,
                    "hidden": False,
                    "comments": "",
                    "tasks": [],
                }
            ],
        }
        refs_payload = ReferencesData().model_dump()
        progress_md = (
            f"# Progresso de Estudos — {name}\n"
            f"*Última atualização: {today_iso}*\n\n"
            "## 1. Métricas Gerais\n"
            "- **Tarefas concluídas:** 0 / 0 (0%)\n"
            "- **Tempo total registrado:** 0h 0m\n"
            "- **Dias ativos (não ocultos):** 1\n\n"
            "## 2. Tópicos Concluídos\n"
            "- Nenhum tópico concluído ainda.\n\n"
            "## 3. Pendências e Gargalos\n"
            "- Nenhuma pendência registrada.\n\n"
            "## 4. Dificuldades Recorrentes\n"
            "Nenhuma dificuldade registrada até o momento.\n\n"
            "## 5. Foco Recomendado para a Próxima Sessão\n"
            "- Adicionar as primeiras tarefas deste plano de estudos.\n"
        )

    refs_model = ReferencesData.model_validate(refs_payload)
    atomic_write_text(
        folder / "study_data.json",
        json.dumps(study_payload, ensure_ascii=False, indent=2) + "\n",
    )
    atomic_write_text(
        folder / "references_data.json",
        json.dumps(refs_model.model_dump(), ensure_ascii=False, indent=2) + "\n",
    )
    atomic_write_text(folder / "PROGRESSO_ESTUDOS.md", progress_md)
    atomic_write_text(folder / "REFERENCIAS_E_METAS.md", render_references_markdown(refs_model))

    index.plans.append(
        PlanSummary(
            id=new_id,
            name=name,
            subtitle=(payload.subtitle or "Plano de Estudos integrado ao NotebookLM").strip(),
            created_at=today_iso,
        )
    )
    index.active_plan_id = new_id
    _save_plans_index(index)
    _sync_plan_to_root(new_id)
    return index


@app.post("/api/plans/activate", response_model=PlansIndex)
def activate_plan(payload: ActivatePlanRequest) -> PlansIndex:
    """Switch the active study plan after flushing current edits back to disk."""
    index = ensure_plans_index()
    if not any(plan.id == payload.plan_id for plan in index.plans):
        raise HTTPException(status_code=404, detail="Plano não encontrado.")

    if index.active_plan_id != payload.plan_id:
        _sync_root_to_plan(index.active_plan_id)
        index.active_plan_id = payload.plan_id
        _save_plans_index(index)
        _sync_plan_to_root(payload.plan_id)
    return index


@app.patch("/api/plans/{plan_id}", response_model=PlansIndex)
def update_plan(plan_id: str, payload: UpdatePlanRequest) -> PlansIndex:
    """Update a study plan's display name and optional subtitle, keeping study_data.json in sync."""
    index = ensure_plans_index()
    target = next((plan for plan in index.plans if plan.id == plan_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="Plano não encontrado.")

    cleaned_name = payload.name.strip()
    if not cleaned_name:
        raise HTTPException(status_code=422, detail="O nome do plano não pode estar vazio.")

    target.name = cleaned_name
    if payload.subtitle is not None:
        target.subtitle = payload.subtitle.strip() or "Plano de Estudos integrado ao NotebookLM"
    _save_plans_index(index)

    # Synchronize meta.project_name inside the plan's study_data.json (and root if active)
    plan_data_file = _plan_folder(plan_id) / "study_data.json"
    files_to_sync = [plan_data_file]
    if index.active_plan_id == plan_id:
        files_to_sync.append(DATA_FILE)
    for data_path in files_to_sync:
        if data_path.exists():
            try:
                raw_data = json.loads(data_path.read_text(encoding="utf-8"))
                if isinstance(raw_data, dict) and isinstance(raw_data.get("meta"), dict):
                    raw_data["meta"]["project_name"] = cleaned_name
                    atomic_write_text(
                        data_path,
                        json.dumps(raw_data, ensure_ascii=False, indent=2) + "\n",
                    )
            except Exception:
                pass

    return index


@app.delete("/api/plans/{plan_id}", response_model=PlansIndex)
def delete_plan(plan_id: str) -> PlansIndex:
    """Delete a study plan (refuses deleting the last remaining plan)."""
    index = ensure_plans_index()
    if len(index.plans) <= 1:
        raise HTTPException(status_code=400, detail="Não é possível excluir o único plano restante.")

    remaining = [plan for plan in index.plans if plan.id != plan_id]
    if len(remaining) == len(index.plans):
        raise HTTPException(status_code=404, detail="Plano não encontrado.")

    folder = _plan_folder(plan_id)
    if folder.exists():
        shutil.rmtree(folder)

    was_active = index.active_plan_id == plan_id
    index.plans = remaining
    if was_active:
        index.active_plan_id = remaining[0].id
        _sync_plan_to_root(index.active_plan_id)

    _save_plans_index(index)
    return index


# ---------------------------------------------------------------------------
# Safe Gemini API Key configuration endpoints (persisted locally to .env)
# ---------------------------------------------------------------------------


def _mask_api_key(key: str) -> str:
    """Return a masked preview of an API key without leaking the full secret."""
    if len(key) <= 8:
        return "••••"
    return f"{key[:4]}••••{key[-4:]}"


@app.get("/api/settings/ui", response_model=UiPreferences)
def get_ui_preferences() -> UiPreferences:
    """Return persistent UI preferences (theme, palette, tutorial_dismissed) from disk."""
    if not UI_PREFS_FILE.exists():
        return UiPreferences()
    try:
        raw = json.loads(UI_PREFS_FILE.read_text(encoding="utf-8"))
        return UiPreferences.model_validate(raw)
    except Exception:
        return UiPreferences()


@app.post("/api/settings/ui", response_model=UiPreferences)
def save_ui_preferences(payload: UiPreferences) -> UiPreferences:
    """Validate and atomically persist UI preferences to data/ui_prefs.json."""
    serialized = json.dumps(payload.model_dump(), ensure_ascii=False, indent=2) + "\n"
    atomic_write_text(UI_PREFS_FILE, serialized)
    return payload


@app.get("/api/settings/api-key", response_model=ApiKeyStatus)
def get_api_key_status(provider: SummaryProvider | None = None) -> ApiKeyStatus:
    """Check whether the active (or requested) Summary API provider is configured without returning raw keys."""
    active_provider, raw_key, model = resolve_provider_config(
        env_path=ENV_FILE,
        provider_override=provider,
    )
    providers_configured = {
        prov: bool(resolve_provider_config(env_path=ENV_FILE, provider_override=prov)[1])
        for prov in PROVIDER_ENV_KEYS
    }

    configured = bool(raw_key and raw_key != PLACEHOLDER_API_KEY)
    return ApiKeyStatus(
        provider=active_provider,  # type: ignore[arg-type]
        configured=configured,
        masked=_mask_api_key(raw_key) if configured else "",
        model=model,
        providers_configured=providers_configured,
    )


@app.post("/api/settings/api-key", response_model=ApiKeyStatus)
def update_api_key_settings(payload: ApiKeyUpdateRequest) -> ApiKeyStatus:
    """Save or clear the chosen Summary API provider key and default model atomically inside .env."""
    current_provider, _, _ = resolve_provider_config(env_path=ENV_FILE)
    target_provider: str = payload.provider or current_provider
    key_env = PROVIDER_ENV_KEYS[target_provider]
    model_env = PROVIDER_MODEL_ENV_KEYS[target_provider]

    existing_lines: list[str] = (
        ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
    )

    updates: dict[str, str | None] = {"AI_SUMMARY_PROVIDER": target_provider}
    if "AI_SUMMARY_PROVIDER" in os.environ:
        os.environ["AI_SUMMARY_PROVIDER"] = target_provider

    if payload.clear_key:
        updates[key_env] = None
        os.environ.pop(key_env, None)
    elif payload.api_key is not None and payload.api_key.strip():
        cleaned_key = payload.api_key.strip()
        updates[key_env] = cleaned_key
        if key_env in os.environ:
            os.environ[key_env] = cleaned_key

    if payload.model is not None and payload.model.strip():
        cleaned_model = payload.model.strip()
        updates[model_env] = cleaned_model
        if model_env in os.environ:
            os.environ[model_env] = cleaned_model

    new_lines: list[str] = []
    handled: set[str] = set()
    for line in existing_lines:
        stripped = line.strip()
        matched_key = None
        for key in updates:
            if stripped.startswith(f"{key}="):
                matched_key = key
                break
        if matched_key is not None:
            handled.add(matched_key)
            val = updates[matched_key]
            if val is not None:
                new_lines.append(f"{matched_key}={val}")
        else:
            new_lines.append(line)

    for key, val in updates.items():
        if key not in handled and val is not None:
            new_lines.append(f"{key}={val}")

    atomic_write_text(ENV_FILE, ("\n".join(new_lines).strip() + "\n") if new_lines else "")
    return get_api_key_status(provider=target_provider)  # type: ignore[arg-type]


@app.get("/api/progress-md", response_class=PlainTextResponse)
def get_progress_md() -> PlainTextResponse:
    """Return the current text of docs/PROGRESSO_ESTUDOS.md."""
    if not PROGRESS_MD_FILE.exists():
        return PlainTextResponse(
            content="# Progresso de Estudos\n\n*Relatório ainda não gerado.*\n",
            media_type="text/markdown; charset=utf-8",
        )
    content = PROGRESS_MD_FILE.read_text(encoding="utf-8")
    return PlainTextResponse(content=content, media_type="text/markdown; charset=utf-8")


@app.get("/api/notebooklm-guide", response_class=PlainTextResponse)
def get_notebooklm_guide() -> PlainTextResponse:
    """Return the NotebookLM / AI tutor prompt guide from docs/GUIA_NOTEBOOKLM.md."""
    if not NOTEBOOKLM_GUIDE_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Arquivo docs/GUIA_NOTEBOOKLM.md não encontrado.",
        )
    content = NOTEBOOKLM_GUIDE_FILE.read_text(encoding="utf-8")
    return PlainTextResponse(content=content, media_type="text/markdown; charset=utf-8")


@app.post("/api/generate-md")
def post_generate_md() -> dict[str, str]:
    """Regenerate docs/PROGRESSO_ESTUDOS.md using the Gemini API when configured."""
    study_data = load_study_data()
    try:
        generated_md = generate_progress_markdown(
            study_data=study_data,
            agent_rules_path=AGENT_RULES_FILE,
            env_path=ENV_FILE,
        )
    except MissingApiKeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MarkdownGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    atomic_write_text(PROGRESS_MD_FILE, generated_md)
    _mirror_active_plan_file("PROGRESSO_ESTUDOS.md", generated_md)
    return {"status": "ok", "content": generated_md}
