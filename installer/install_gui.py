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
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:  # pragma: no cover - allow headless unit tests when Tk is unavailable
    tk = None  # type: ignore[assignment]
    filedialog = None  # type: ignore[assignment]
    messagebox = None  # type: ignore[assignment]
    ttk = None  # type: ignore[assignment]

_TK_BASE = tk.Tk if tk is not None else object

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
STARTER_EXCLUDED_FILES = {
    "sync_to_public.py",
    "run_server.sh",
    "start_tracker_silent.vbs",
    "setup_windows_app.ps1",
    "setup_windows_app.py",
}
_STARTER_EXCLUDED_PREFIXES = ("design-" + "lab.",)


def _enable_windows_dpi_awareness() -> None:
    """Enable per-monitor/system DPI awareness on Windows before creating Tk windows."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def has_existing_personal_data(source_root: Path) -> bool:
    """Return True if source_root contains personal study plans outside a starter release."""
    if (source_root / "RELEASE_STARTER").exists():
        return False
    data_dir = source_root / "data"
    return (data_dir / "plans.json").exists() or (data_dir / "study_data.json").exists()


def _ignore_copy(
    _directory: str,
    names: list[str],
    *,
    exclude_git: bool = False,
    exclude_dev: bool = False,
) -> set[str]:
    """Filter out virtual environments, caches, temporary artifacts, and optionally .git or dev files."""
    ignored: set[str] = set()
    for name in names:
        if (
            name in EXCLUDED_DIRS
            or name in EXCLUDED_FILES
            or name.endswith(".tmp")
            or (exclude_git and name == ".git")
            or (
                exclude_dev
                and (name in STARTER_EXCLUDED_FILES or name.startswith(_STARTER_EXCLUDED_PREFIXES))
            )
        ):
            ignored.add(name)
    return ignored


def copy_app_files(source_root: Path, target_dir: Path, mode: str = "migrate") -> bool:
    """Copy Folio files to target_dir safely, guarding against self-copy and nested recursion.

    Returns True when files were copied, or False when source_root and target_dir are identical.
    """
    source_resolved = source_root.resolve()
    target_resolved = target_dir.resolve()

    if target_resolved != source_resolved and target_resolved.is_relative_to(source_resolved):
        raise ValueError("A pasta de instalação não pode ficar dentro da própria pasta do instalador.")

    if target_resolved == source_resolved:
        return False

    is_starter = mode == "starter"
    shutil.copytree(
        source_resolved,
        target_resolved,
        ignore=lambda d, names: _ignore_copy(
            d, names, exclude_git=is_starter, exclude_dev=is_starter
        ),
        dirs_exist_ok=True,
    )
    return True


def _run_checked_command(cmd: list[str], error_prefix: str) -> None:
    """Run a subprocess command and surface captured stdout/stderr in PT-BR on failure."""
    try:
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.CalledProcessError as exc:
        raw_details = "\n".join(
            part for part in ((exc.stderr or "").strip(), (exc.stdout or "").strip()) if part
        )
        lines = raw_details.splitlines()[-12:]
        details = "\n".join(lines).strip()
        if len(details) > 800:
            details = details[-800:]
        if details:
            raise RuntimeError(f"{error_prefix}\n\nDetalhes:\n{details}") from exc
        raise RuntimeError(error_prefix) from exc


def _write_starter_dataset(target_dir: Path) -> None:
    """Populate target_dir with clean R1 multi-plan starter tutorial data (no personal state)."""
    data_dir = target_dir / "data"
    docs_dir = target_dir / "docs"
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    # Remove legacy root files so R1 starts cleanly without root mirrors
    for legacy_path in (
        data_dir / "study_data.json",
        data_dir / "references_data.json",
        docs_dir / "PROGRESSO_ESTUDOS.md",
        docs_dir / "REFERENCIAS_E_METAS.md",
    ):
        legacy_path.unlink(missing_ok=True)

    # Clear any copied personal runtime state, backups, or secrets
    (data_dir / "ui_prefs.json").unlink(missing_ok=True)
    (data_dir / "plans.json").unlink(missing_ok=True)
    (target_dir / ".env").unlink(missing_ok=True)
    for stale_dir in (data_dir / ".backups", data_dir / "plans"):
        if stale_dir.exists():
            shutil.rmtree(stale_dir)

    plan_id = "plan-001"
    plan_name = "Plano de Estudos"
    today_iso = datetime.datetime.now().strftime("%Y-%m-%d")

    plan_dir = data_dir / "plans" / plan_id
    plan_dir.mkdir(parents=True, exist_ok=True)

    study_data = build_starter_study_data(plan_name)
    refs_data = build_starter_references_data()
    progress_md = build_starter_progress_md(plan_name)
    refs_md = build_starter_references_md(refs_data)

    (plan_dir / "study_data.json").write_text(
        json.dumps(study_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (plan_dir / "references_data.json").write_text(
        json.dumps(refs_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (plan_dir / "PROGRESSO_ESTUDOS.md").write_text(progress_md, encoding="utf-8")
    (plan_dir / "REFERENCIAS_E_METAS.md").write_text(refs_md, encoding="utf-8")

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
        json.dumps(plans_index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    (docs_dir / "CHANGELOG_IA.md").write_text(
        "# Changelog da IA — Folio\n\n"
        "## Inicialização\n"
        "- **Ação:** Instalação inicial com plano modelo de tutorial.\n"
        "- **Motivo:** Onboarding do usuário.\n",
        encoding="utf-8",
    )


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

    with tempfile.NamedTemporaryFile("w", suffix=".vbs", encoding="utf-16", delete=False) as tmp:
        tmp.write("\n".join(lines) + "\n")
        tmp_path = Path(tmp.name)

    try:
        subprocess.run(
            ["cscript.exe", "//nologo", str(tmp_path)],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    finally:
        tmp_path.unlink(missing_ok=True)


class FolioInstallerApp(_TK_BASE):  # type: ignore[valid-type, misc]
    """Polished Tkinter installer styled in Folio's Terracota & Cream theme."""

    def __init__(self) -> None:
        if tk is None:
            raise RuntimeError("Tkinter não está disponível neste ambiente.")
        _enable_windows_dpi_awareness()
        super().__init__()
        self.dpi_scale = max(1.0, float(self.winfo_fpixels("1i")) / 96.0)
        self.title("Instalador — Folio")
        self.geometry(f"{int(560 * self.dpi_scale)}x{int(520 * self.dpi_scale)}")
        self.resizable(False, False)
        self.configure(bg="#fdf1ee")

        self.has_existing_personal_data = has_existing_personal_data(SOURCE_ROOT)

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
        s = self.dpi_scale
        pad_x = int(24 * s)
        pad_y = int(16 * s)

        # Header banner using pack() so high-DPI font scaling never clips or overlaps
        header = tk.Frame(self, bg="#230b04", padx=pad_x, pady=int(18 * s))
        header.pack(fill="x")

        icon_size = int(56 * s)
        canvas = tk.Canvas(header, width=icon_size, height=icon_size, bg="#230b04", highlightthickness=0)
        canvas.pack(side="left", padx=(0, int(14 * s)))
        canvas.create_rectangle(2 * s, 2 * s, 54 * s, 54 * s, fill="#fdf1ee", outline="#e34b22", width=2)
        canvas.create_polygon(11 * s, 22 * s, 27 * s, 26 * s, 27 * s, 44 * s, 11 * s, 40 * s, fill="#e34b22")
        canvas.create_polygon(45 * s, 22 * s, 29 * s, 26 * s, 29 * s, 44 * s, 45 * s, 40 * s, fill="#230b04")
        canvas.create_polygon(
            28 * s, 8 * s, 31 * s, 15 * s, 38 * s, 18 * s, 31 * s, 21 * s,
            28 * s, 28 * s, 25 * s, 21 * s, 18 * s, 18 * s, 25 * s, 15 * s,
            fill="#73e84c",
            outline="#230b04",
        )

        title_col = tk.Frame(header, bg="#230b04")
        title_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            title_col,
            text="Folio",
            font=("Segoe UI", 20, "bold"),
            fg="#fdf1ee",
            bg="#230b04",
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Plano de Estudos integrado ao NotebookLM · Instalador Windows 11",
            font=("Segoe UI", 9),
            fg="#cdef7f",
            bg="#230b04",
            anchor="w",
        ).pack(anchor="w")

        body = tk.Frame(self, bg="#fdf1ee", padx=pad_x, pady=pad_y)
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
            raw_target = self.target_var.get().strip()
            if not raw_target:
                raise ValueError("Escolha uma pasta de instalação válida.")
            target_dir = Path(raw_target).resolve()
            mode = self.mode_var.get()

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
            if (
                target_dir.exists()
                and (target_dir / "data").exists()
                and not (target_dir / "RELEASE_STARTER").exists()
            ):
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                backup_dir = target_dir.parent / f"{target_dir.name}-backup-{stamp}"
                shutil.copytree(target_dir, backup_dir, ignore=_ignore_copy)
                self._append_log(f"    Backup salvo em: {backup_dir}")

            self._append_log(f"3/6 Copiando arquivos para {target_dir}...", 38)
            copied = copy_app_files(SOURCE_ROOT, target_dir, mode=mode)
            if not copied:
                self._append_log("    Pasta de destino é a mesma da origem — atualizando no local.")
            marker = target_dir / "RELEASE_STARTER"
            if marker.exists():
                marker.unlink()

            if mode == "starter":
                self._append_log("    Gerando tarefas-modelo de tutorial com datas atuais...", 48)
                _write_starter_dataset(target_dir)

            self._append_log("4/6 Gerando logo oficial Folio (static/app_icon.ico)...", 58)
            ico_path = generate_ico_file(target_dir / "static" / "app_icon.ico")

            self._append_log("5/6 Criando ambiente Python nativo (.venv-win) e instalando pacotes...", 72)
            venv_dir = target_dir / ".venv-win"
            if not venv_dir.exists():
                _run_checked_command(
                    [sys.executable, "-m", "venv", str(venv_dir)],
                    "Falha ao criar o ambiente Python (.venv-win).",
                )

            venv_python = venv_dir / "Scripts" / "python.exe"
            venv_pythonw = venv_dir / "Scripts" / "pythonw.exe"
            _run_checked_command(
                [
                    str(venv_python),
                    "-m",
                    "pip",
                    "install",
                    "--quiet",
                    "-r",
                    str(target_dir / "requirements-desktop.txt"),
                ],
                "Falha ao instalar os pacotes do Folio via pip. Verifique sua conexão com a internet.",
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
    _enable_windows_dpi_awareness()
    app = FolioInstallerApp()
    app.mainloop()
