"""Build a single standalone Windows 11 executable: dist/Folio.exe (via PyInstaller).

Run using the Windows virtual environment Python:
    .venv-win\\Scripts\\python.exe scripts\\build_exe.py
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.generate_icon import generate_ico_file


def ensure_pyinstaller() -> None:
    """Install PyInstaller only if it is not already available in the current environment."""
    if importlib.util.find_spec("PyInstaller") is None:
        print("==> 2/3 Instalando PyInstaller no ambiente Windows...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "pyinstaller"], check=True)
    else:
        print("==> 2/3 PyInstaller ja instalado no ambiente Windows.")


def build_pyinstaller_command(root: Path, ico_path: Path) -> list[str]:
    """Build the PyInstaller CLI invocation with bundled assets, webview, and google.genai."""
    sep = os.pathsep  # ';' on Windows
    return [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "Folio",
        "--icon",
        str(ico_path),
        "--paths",
        str(root),
        "--add-data",
        f"{root / 'static'}{sep}static",
        "--add-data",
        f"{root / 'AGENT_RULES.md'}{sep}.",
        "--add-data",
        f"{root / 'AGENTS.md'}{sep}.",
        "--add-data",
        f"{root / 'CLAUDE.md'}{sep}.",
        "--add-data",
        f"{root / '.agents'}{sep}.agents",
        "--add-data",
        f"{root / 'docs' / 'GUIA_NOTEBOOKLM.md'}{sep}docs",
        "--add-data",
        f"{root / 'docs' / 'TUTORIAL.md'}{sep}docs",
        "--collect-all",
        "webview",
        "--hidden-import",
        "google.genai",
        "--collect-submodules",
        "google.genai",
        "--collect-submodules",
        "uvicorn",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.loops.asyncio",
        "--hidden-import",
        "uvicorn.protocols",
        "--hidden-import",
        "uvicorn.protocols.http",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.http.h11_impl",
        "--hidden-import",
        "uvicorn.protocols.http.httptools_impl",
        "--hidden-import",
        "uvicorn.protocols.websockets",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--hidden-import",
        "uvicorn.lifespan.off",
        str(root / "app" / "desktop.py"),
    ]


def main() -> None:
    """Compile Folio into a single windowed Windows executable with embedded icon and assets."""
    if sys.platform != "win32":
        raise SystemExit(
            "Execute este script com o Python nativo do Windows (ex: .venv-win\\Scripts\\python.exe scripts\\build_exe.py)."
        )

    print("==> 1/3 Gerando icone oficial Folio (static/app_icon.ico)...")
    ico_path = generate_ico_file(ROOT / "static" / "app_icon.ico")

    ensure_pyinstaller()

    print("==> 3/3 Compilando dist/Folio.exe (pode levar ~30-60s)...")
    cmd = build_pyinstaller_command(ROOT, ico_path)

    subprocess.run(cmd, cwd=str(ROOT), check=True)
    exe_path = ROOT / "dist" / "Folio.exe"
    print(f"\nPronto! Executavel unico gerado em: {exe_path}")
    print("Basta colocar Folio.exe em qualquer pasta (ex: Documentos\\Folio) e dar 2 cliques!")
    print("Na 1a execucao ele cria automaticamente data/plans.json, data/plans/plan-001/, docs/ e AGENT_RULES.md.")


if __name__ == "__main__":
    main()
