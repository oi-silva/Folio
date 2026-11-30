"""Build a clean, shareable Windows release archive with tutorial starter tasks (no personal data)."""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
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


def build_starter_release() -> Path:
    """Create dist/Folio-Windows-Starter.zip with tutorial tasks and zero personal secrets."""
    dist_dir = ROOT / "dist"
    stage_dir = dist_dir / "Folio-Windows-Starter"
    zip_path = dist_dir / "Folio-Windows-Starter.zip"

    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    for rel_file in INCLUDE_FILES:
        src = ROOT / rel_file
        if src.exists():
            shutil.copy2(src, stage_dir / rel_file)

    for rel_dir in INCLUDE_DIRS:
        src_dir = ROOT / rel_dir
        dst_dir = stage_dir / rel_dir
        shutil.copytree(
            src_dir,
            dst_dir,
            ignore=lambda _d, names: {
                n
                for n in names
                if n == "__pycache__"
                or n.endswith(".pyc")
                or n.startswith(EXCLUDED_STATIC_PREFIXES)
            },
        )

    # Pre-generate the Folio .ico inside the release package
    generate_ico_file(stage_dir / "static" / "app_icon.ico")

    # Copy only generic governance docs + generate fresh tutorial starter data
    docs_dir = stage_dir / "docs"
    data_dir = stage_dir / "data"
    docs_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    for doc_name in ("GUIA_NOTEBOOKLM.md", "TUTORIAL.md"):
        doc_src = ROOT / "docs" / doc_name
        if doc_src.exists():
            shutil.copy2(doc_src, docs_dir / doc_name)

    starter_study = build_starter_study_data("Plano de Estudos")
    starter_refs = build_starter_references_data()
    (data_dir / "study_data.json").write_text(
        json.dumps(starter_study, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (data_dir / "references_data.json").write_text(
        json.dumps(starter_refs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (docs_dir / "PROGRESSO_ESTUDOS.md").write_text(
        build_starter_progress_md("Plano de Estudos"), encoding="utf-8"
    )
    (docs_dir / "REFERENCIAS_E_METAS.md").write_text(
        build_starter_references_md(starter_refs), encoding="utf-8"
    )
    (docs_dir / "CHANGELOG_IA.md").write_text(
        "# Changelog da IA — Folio\n\n## Inicialização\n- **Ação:** Instalação inicial com plano modelo de tutorial.\n- **Motivo:** Onboarding do usuário.\n",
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
