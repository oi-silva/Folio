"""Build a clean, shareable Windows release archive with tutorial starter tasks (no personal data)."""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.starter_template import (
    build_starter_progress_md,
    build_starter_references_data,
    build_starter_references_md,
    build_starter_study_data,
)
from scripts.generate_icon import generate_ico_file

INCLUDE_FILES = [
    "README.md",
    "AGENT_RULES.md",
    "AGENTS.md",
    "CLAUDE.md",
    "requirements.txt",
    "requirements-desktop.txt",
    ".env.example",
    ".gitignore",
    "Instalar_Folio.bat",
    "Desinstalar_Folio.bat",
]

INCLUDE_DIRS = [
    "app",
    "installer",
    "static",
    "scripts",
    ".agents",
]

EXCLUDED_STATIC_PREFIXES = ("design-",)
EXCLUDED_SCRIPTS = {
    "sync_to_public.py",
    "run_server.sh",
    "start_tracker_silent.vbs",
    "setup_windows_app.ps1",
    "setup_windows_app.py",
}
EXCLUDED_JUNK_NAMES = {"__pycache__", ".pytest_cache", ".DS_Store", "Thumbs.db"}


def build_starter_release(root: Path | None = None) -> Path:
    """Create dist/Folio-Windows-Starter.zip with R1 multi-plan starter tasks and zero personal secrets."""
    base_root = root if root is not None else ROOT
    dist_dir = base_root / "dist"
    stage_dir = dist_dir / "Folio-Windows-Starter"
    zip_path = dist_dir / "Folio-Windows-Starter.zip"

    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    for rel_file in INCLUDE_FILES:
        src = base_root / rel_file
        if src.exists():
            shutil.copy2(src, stage_dir / rel_file)

    for rel_dir in INCLUDE_DIRS:
        src_dir = base_root / rel_dir
        dst_dir = stage_dir / rel_dir
        if not src_dir.exists():
            continue
        shutil.copytree(
            src_dir,
            dst_dir,
            ignore=lambda _d, names, current_dir=rel_dir: {
                n
                for n in names
                if n in EXCLUDED_JUNK_NAMES
                or n.endswith((".pyc", ".tmp"))
                or n.startswith(EXCLUDED_STATIC_PREFIXES)
                or (current_dir == "scripts" and n in EXCLUDED_SCRIPTS)
            },
        )

    # Pre-generate the Folio .ico inside the release package
    generate_ico_file(stage_dir / "static" / "app_icon.ico")

    # Copy only generic governance docs + generate fresh R1 tutorial starter data (plan-001)
    docs_dir = stage_dir / "docs"
    data_dir = stage_dir / "data"
    plan_id = "plan-001"
    plan_name = "Plano de Estudos"
    plan_dir = data_dir / "plans" / plan_id

    docs_dir.mkdir(parents=True, exist_ok=True)
    plan_dir.mkdir(parents=True, exist_ok=True)

    for doc_name in ("GUIA_NOTEBOOKLM.md", "TUTORIAL.md"):
        doc_src = base_root / "docs" / doc_name
        if doc_src.exists():
            shutil.copy2(doc_src, docs_dir / doc_name)

    starter_study = build_starter_study_data(plan_name)
    starter_refs = build_starter_references_data()
    today_iso = datetime.now().strftime("%Y-%m-%d")

    (plan_dir / "study_data.json").write_text(
        json.dumps(starter_study, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (plan_dir / "references_data.json").write_text(
        json.dumps(starter_refs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (plan_dir / "PROGRESSO_ESTUDOS.md").write_text(
        build_starter_progress_md(plan_name), encoding="utf-8"
    )
    (plan_dir / "REFERENCIAS_E_METAS.md").write_text(
        build_starter_references_md(starter_refs), encoding="utf-8"
    )

    plans_index = {
        "active_plan_id": plan_id,
        "plans": [
            {
                "id": plan_id,
                "name": plan_name,
                "subtitle": "Plano de Estudos integrado ao NotebookLM",
                "created_at": today_iso,
            }
        ],
    }
    (data_dir / "plans.json").write_text(
        json.dumps(plans_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    (docs_dir / "CHANGELOG_IA.md").write_text(
        "# Changelog da IA — Folio\n\n"
        "## Inicialização\n"
        "- **Ação:** Instalação inicial com plano modelo de tutorial.\n"
        "- **Motivo:** Onboarding do usuário.\n",
        encoding="utf-8",
    )

    # Marker tells install_gui.py to default to clean starter onboarding mode
    (stage_dir / "RELEASE_STARTER").write_text("starter\n", encoding="utf-8")

    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(stage_dir.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, arcname=file_path.relative_to(dist_dir))

    return zip_path


if __name__ == "__main__":
    archive = build_starter_release()
    print(f"Created clean starter release archive: {archive}")
