"""Build a single standalone Windows 11 executable: dist/Folio.exe (via PyInstaller).

Run using the Windows virtual environment Python:
    .venv-win\\Scripts\\python.exe scripts\\build_exe.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.generate_icon import generate_ico_file


def main() -> None:
    """Compile Folio into a single windowed Windows executable with embedded icon and assets."""
    if sys.platform != "win32":
        raise SystemExit(
            "Execute este script com o Python nativo do Windows (ex: .venv-win\\Scripts\\python.exe scripts\\build_exe.py)."
        )

    print("==> 1/3 Gerando icone oficial Folio (static/app_icon.ico)...")
    ico_path = generate_ico_file(ROOT / "static" / "app_icon.ico")

    print("==> 2/3 Garantindo PyInstaller instalado no ambiente Windows...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "pyinstaller"], check=True)

    print("==> 3/3 Compilando dist/Folio.exe (pode levar ~30-60s)...")
    sep = os.pathsep  # ';' on Windows
    cmd = [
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
        "--add-data",
        f"{ROOT / 'static'}{sep}static",
        "--add-data",
        f"{ROOT / 'AGENT_RULES.md'}{sep}.",
        "--add-data",
        f"{ROOT / 'AGENTS.md'}{sep}.",
        "--add-data",
        f"{ROOT / 'CLAUDE.md'}{sep}.",
        "--add-data",
        f"{ROOT / '.agents'}{sep}.agents",
        "--add-data",
        f"{ROOT / 'docs' / 'GUIA_NOTEBOOKLM.md'}{sep}docs",
        "--add-data",
        f"{ROOT / 'docs' / 'TUTORIAL.md'}{sep}docs",
        "--collect-all",
        "webview",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols",
        "--hidden-import",
        "uvicorn.protocols.http",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.http.h11_impl",
        "--hidden-import",
        "uvicorn.protocols.websockets",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan",
        "--hidden-import",
        "uvicorn.lifespan.on",
        str(ROOT / "app" / "desktop.py"),
    ]

    subprocess.run(cmd, cwd=str(ROOT), check=True)
    exe_path = ROOT / "dist" / "Folio.exe"
    print(f"\nPronto! Executavel unico gerado em: {exe_path}")
    print("Basta colocar Folio.exe em qualquer pasta (ex: C:\\Users\\...\\Folio) e dar 2 cliques!")
    print("Na 1a execucao ele cria automaticamente data/, docs/ e AGENT_RULES.md ao lado do .exe.")


if __name__ == "__main__":
    main()
