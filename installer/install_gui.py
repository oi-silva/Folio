"""Graphical Windows 11 installer for Folio — Plano de Estudos (Tkinter stdlib GUI)."""

from __future__ import annotations

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

SOURCE_ROOT = Path(__file__).resolve().parent.parent
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from app.starter_template import (
    build_starter_progress_md,
    build_starter_references_data,
    build_starter_references_md,
    build_starter_study_data,
)
from scripts.generate_icon import generate_ico_file

EXCLUDED_DIRS = {
    ".venv",
    ".venv-win",
    "__pycache__",
    ".pytest_cache",
    ".webview_profile",
    "dist",
    "build",
}
EXCLUDED_FILES = {"tracker.log"}


def _ignore_copy(_directory: str, names: list[str]) -> set[str]:
    """Filter out virtual environments, caches, and temporary artifacts."""
    ignored: set[str] = set()
    for name in names:
        if name in EXCLUDED_DIRS or name in EXCLUDED_FILES or name.endswith(".tmp"):
            ignored.add(name)
    return ignored


def _write_starter_dataset(target_dir: Path) -> None:
    """Populate target_dir with fresh tutorial tasks, references, and progress report."""
    data_dir = target_dir / "data"
    docs_dir = target_dir / "docs"
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    # Remove any old multi-plan registry so starter mode boots cleanly with the tutorial plan
    plans_index = data_dir / "plans.json"
    plans_dir = data_dir / "plans"
    if plans_index.exists():
        plans_index.unlink()
    if plans_dir.exists():
        shutil.rmtree(plans_dir)

    study_data = build_starter_study_data("Plano de Estudos")
    refs_data = build_starter_references_data()
    progress_md = build_starter_progress_md("Plano de Estudos")
    refs_md = build_starter_references_md(refs_data)

    (data_dir / "study_data.json").write_text(
        json.dumps(study_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (data_dir / "references_data.json").write_text(
        json.dumps(refs_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (docs_dir / "PROGRESSO_ESTUDOS.md").write_text(progress_md, encoding="utf-8")
    (docs_dir / "REFERENCIAS_E_METAS.md").write_text(refs_md, encoding="utf-8")

    # Never carry over another user's local .env in starter mode
    env_file = target_dir / ".env"
    if env_file.exists():
        env_file.unlink()


def _create_windows_shortcuts(
    pythonw_path: Path,
    target_dir: Path,
    ico_path: Path,
    create_desktop: bool,
) -> None:
    """Create Start Menu, optional Desktop, and Uninstaller shortcuts with the Folio .ico."""
    uninstall_script = target_dir / "installer" / "uninstall_gui.py"
    lines = [
        'Set sh = CreateObject("WScript.Shell")',
        'Set fso = CreateObject("Scripting.FileSystemObject")',
        'programsDir = sh.SpecialFolders("Programs") & "\\Folio"',
        "If Not fso.FolderExists(programsDir) Then fso.CreateFolder(programsDir)",
        'startLnk = programsDir & "\\Folio.lnk"',
        'uninstallLnk = programsDir & "\\Desinstalar Folio.lnk"',
        'desktopLnk = sh.SpecialFolders("Desktop") & "\\Folio.lnk"',
        'oldDesktopLnk = sh.SpecialFolders("Desktop") & "\\Study Tracker.lnk"',
        'oldStartLnk = sh.SpecialFolders("Programs") & "\\Study Tracker.lnk"',
        "If fso.FileExists(oldDesktopLnk) Then fso.DeleteFile(oldDesktopLnk)",
        "If fso.FileExists(oldStartLnk) Then fso.DeleteFile(oldStartLnk)",
        "",
        'Set sc = sh.CreateShortcut(startLnk)',
        f'sc.TargetPath = "{pythonw_path}"',
        'sc.Arguments = "-m app.desktop"',
        f'sc.WorkingDirectory = "{target_dir}"',
        f'sc.IconLocation = "{ico_path},0"',
        'sc.Description = "Folio — Plano de Estudos integrado ao NotebookLM"',
        "sc.Save",
    ]

    if create_desktop:
        lines.extend(
            [
                "",
                'Set scDesk = sh.CreateShortcut(desktopLnk)',
                f'scDesk.TargetPath = "{pythonw_path}"',
                'scDesk.Arguments = "-m app.desktop"',
                f'scDesk.WorkingDirectory = "{target_dir}"',
                f'scDesk.IconLocation = "{ico_path},0"',
                'scDesk.Description = "Folio — Plano de Estudos integrado ao NotebookLM"',
                "scDesk.Save",
            ]
        )

    lines.extend(
        [
            "",
            'Set scUn = sh.CreateShortcut(uninstallLnk)',
            f'scUn.TargetPath = "{pythonw_path}"',
            f'scUn.Arguments = """{uninstall_script}"""',
            f'scUn.WorkingDirectory = "{target_dir}"',
            f'scUn.IconLocation = "{ico_path},0"',
            'scUn.Description = "Desinstalar Folio"',
            "scUn.Save",
        ]
    )

    with tempfile.NamedTemporaryFile("w", suffix=".vbs", encoding="utf-8", delete=False) as tmp:
        tmp.write("\n".join(lines) + "\n")
        tmp_path = Path(tmp.name)

    try:
        subprocess.run(["cscript.exe", "//nologo", str(tmp_path)], check=True)
    finally:
        tmp_path.unlink(missing_ok=True)


class FolioInstallerApp(tk.Tk):
    """Polished Tkinter installer styled in Folio's Terracota & Cream theme."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Instalador — Folio")
        self.geometry("560x500")
        self.resizable(False, False)
        self.configure(bg="#fdf1ee")

        self.has_existing_personal_data = (SOURCE_ROOT / "data" / "study_data.json").exists() and not (
            SOURCE_ROOT / "RELEASE_STARTER"
        ).exists()

        default_target = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Folio"
        self.target_var = tk.StringVar(value=str(default_target))
        self.mode_var = tk.StringVar(
            value="migrate" if self.has_existing_personal_data else "starter"
        )
        self.desktop_shortcut_var = tk.BooleanVar(value=True)
        self.installed_pythonw: Path | None = None
        self.installed_dir: Path | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        """Render the installer layout."""
        # Header banner
        header = tk.Frame(self, bg="#230b04", height=94)
        header.pack(fill="x")
        header.pack_propagate(False)

        # Mini geometric Folio open-book icon on Canvas
        canvas = tk.Canvas(header, width=56, height=56, bg="#230b04", highlightthickness=0)
        canvas.place(x=24, y=19)
        canvas.create_rectangle(2, 2, 54, 54, fill="#fdf1ee", outline="#e34b22", width=2)
        canvas.create_polygon(11, 22, 27, 26, 27, 44, 11, 40, fill="#e34b22")
        canvas.create_polygon(45, 22, 29, 26, 29, 44, 45, 40, fill="#230b04")
        canvas.create_polygon(28, 8, 31, 15, 38, 18, 31, 21, 28, 28, 25, 21, 18, 18, 25, 15, fill="#73e84c", outline="#230b04")

        tk.Label(
            header,
            text="Folio",
            font=("Segoe UI", 20, "bold"),
            fg="#fdf1ee",
            bg="#230b04",
        ).place(x=94, y=18)
        tk.Label(
            header,
            text="Plano de Estudos integrado ao NotebookLM · Instalador Windows 11",
            font=("Segoe UI", 9),
            fg="#cdef7f",
            bg="#230b04",
        ).place(x=94, y=54)

        body = tk.Frame(self, bg="#fdf1ee", padx=24, pady=16)
        body.pack(fill="both", expand=True)

        # Install location
        tk.Label(
            body,
            text="Pasta de instalação:",
            font=("Segoe UI", 9, "bold"),
            fg="#230b04",
            bg="#fdf1ee",
        ).pack(anchor="w")

        path_row = tk.Frame(body, bg="#fdf1ee")
        path_row.pack(fill="x", pady=(4, 12))
        tk.Entry(
            path_row,
            textvariable=self.target_var,
            font=("Segoe UI", 9),
            bg="#ffffff",
            fg="#230b04",
            relief="solid",
            bd=1,
        ).pack(side="left", fill="x", expand=True, ipady=4)
        tk.Button(
            path_row,
            text="Escolher...",
            command=self._choose_folder,
            bg="#ffffff",
            fg="#230b04",
            relief="solid",
            bd=1,
            padx=10,
            cursor="hand2",
        ).pack(side="left", padx=(8, 0))

        # Dataset mode choice
        tk.Label(
            body,
            text="Dados iniciais:",
            font=("Segoe UI", 9, "bold"),
            fg="#230b04",
            bg="#fdf1ee",
        ).pack(anchor="w")

        if self.has_existing_personal_data:
            tk.Radiobutton(
                body,
                text="Manter meus planos e tarefas atuais (migração completa + backup)",
                variable=self.mode_var,
                value="migrate",
                bg="#fdf1ee",
                fg="#230b04",
                activebackground="#fdf1ee",
                font=("Segoe UI", 9),
            ).pack(anchor="w", pady=(3, 0))

        tk.Radiobutton(
            body,
            text="Instalação limpa com tarefas-modelo (tutorial ensinando a usar o Folio)",
            variable=self.mode_var,
            value="starter",
            bg="#fdf1ee",
            fg="#230b04",
            activebackground="#fdf1ee",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 8))

        tk.Checkbutton(
            body,
            text="Criar atalho 'Folio' na Área de Trabalho (além do Menu Iniciar)",
            variable=self.desktop_shortcut_var,
            bg="#fdf1ee",
            fg="#230b04",
            activebackground="#fdf1ee",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 12))

        # Progress bar & log
        self.progress = ttk.Progressbar(body, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 6))

        self.status_label = tk.Label(
            body,
            text="Pronto para instalar.",
            font=("Segoe UI", 9),
            fg="#5c392d",
            bg="#fdf1ee",
            anchor="w",
        )
        self.status_label.pack(fill="x")

        self.log_box = tk.Text(
            body,
            height=6,
            font=("Consolas", 8),
            bg="#ffffff",
            fg="#230b04",
            relief="solid",
            bd=1,
            state="disabled",
        )
        self.log_box.pack(fill="both", expand=True, pady=(6, 12))

        # Action buttons
        footer = tk.Frame(body, bg="#fdf1ee")
        footer.pack(fill="x")

        self.btn_install = tk.Button(
            footer,
            text="Instalar Folio",
            command=self._start_install,
            bg="#e34b22",
            fg="#ffffff",
            activebackground="#c93e18",
            activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=18,
            pady=7,
            cursor="hand2",
        )
        self.btn_install.pack(side="right")

        self.btn_launch = tk.Button(
            footer,
            text="Abrir Folio Agora",
            command=self._launch_installed_app,
            bg="#73e84c",
            fg="#0f2b05",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=16,
            pady=7,
            cursor="hand2",
        )

        tk.Button(
            footer,
            text="Fechar",
            command=self.destroy,
            bg="#fdf1ee",
            fg="#5c392d",
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side="left")

    def _choose_folder(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.target_var.get())
        if chosen:
            self.target_var.set(chosen)

    def _append_log(self, text: str, pct: int | None = None) -> None:
        def _update() -> None:
            self.status_label.config(text=text)
            self.log_box.config(state="normal")
            self.log_box.insert("end", text + "\n")
            self.log_box.see("end")
            self.log_box.config(state="disabled")
            if pct is not None:
                self.progress["value"] = pct

        self.after(0, _update)

    def _start_install(self) -> None:
        if sys.platform != "win32":
            messagebox.showerror("Sistema incompatível", "Este instalador deve ser executado no Windows 11.")
            return

        self.btn_install.config(state="disabled", text="Instalando...")
        threading.Thread(target=self._run_install_worker, daemon=True).start()

    def _run_install_worker(self) -> None:
        try:
            target_dir = Path(self.target_var.get().strip()).resolve()
            appdata = Path(os.environ["APPDATA"])
            startup_vbs = (
                appdata
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
                / "Startup"
                / "start_tracker_silent.vbs"
            )

            self._append_log("1/6 Limpando auto-start antigo (se houver)...", 10)
            if startup_vbs.exists():
                startup_vbs.unlink()

            self._append_log("2/6 Verificando backup de segurança...", 22)
            if target_dir.exists() and (target_dir / "data").exists():
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                backup_dir = target_dir.parent / f"{target_dir.name}-backup-{stamp}"
                shutil.copytree(target_dir, backup_dir, ignore=_ignore_copy)
                self._append_log(f"    Backup salvo em: {backup_dir}")

            self._append_log(f"3/6 Copiando arquivos para {target_dir}...", 38)
            shutil.copytree(SOURCE_ROOT, target_dir, ignore=_ignore_copy, dirs_exist_ok=True)
            marker = target_dir / "RELEASE_STARTER"
            if marker.exists():
                marker.unlink()

            if self.mode_var.get() == "starter":
                self._append_log("    Gerando tarefas-modelo de tutorial com datas atuais...", 48)
                _write_starter_dataset(target_dir)

            self._append_log("4/6 Gerando logo oficial Folio (static/app_icon.ico)...", 58)
            ico_path = generate_ico_file(target_dir / "static" / "app_icon.ico")

            self._append_log("5/6 Criando ambiente Python nativo (.venv-win) e instalando pacotes...", 72)
            venv_dir = target_dir / ".venv-win"
            if not venv_dir.exists():
                subprocess.run(
                    [sys.executable, "-m", "venv", str(venv_dir)],
                    check=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )

            venv_python = venv_dir / "Scripts" / "python.exe"
            venv_pythonw = venv_dir / "Scripts" / "pythonw.exe"
            subprocess.run(
                [str(venv_python), "-m", "pip", "install", "--quiet", "-r", str(target_dir / "requirements-desktop.txt")],
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

            self._append_log("6/6 Criando atalhos do Folio com ícone próprio...", 92)
            _create_windows_shortcuts(
                pythonw_path=venv_pythonw,
                target_dir=target_dir,
                ico_path=ico_path,
                create_desktop=self.desktop_shortcut_var.get(),
            )

            self.installed_pythonw = venv_pythonw
            self.installed_dir = target_dir
            self._append_log("Instalação concluída com sucesso!", 100)

            def _on_done() -> None:
                self.btn_install.pack_forget()
                self.btn_launch.pack(side="right")

            self.after(0, _on_done)
        except Exception as exc:
            self._append_log(f"ERRO: {exc}")

            def _on_fail() -> None:
                self.btn_install.config(state="normal", text="Tentar Novamente")
                messagebox.showerror("Erro na instalação", str(exc))

            self.after(0, _on_fail)

    def _launch_installed_app(self) -> None:
        if self.installed_pythonw and self.installed_dir:
            subprocess.Popen(
                [str(self.installed_pythonw), "-m", "app.desktop"],
                cwd=str(self.installed_dir),
            )
            self.destroy()


if __name__ == "__main__":
    app = FolioInstallerApp()
    app.mainloop()
