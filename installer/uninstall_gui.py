"""Graphical Windows 11 uninstaller for Folio — Plano de Estudos (Tkinter stdlib GUI)."""

from __future__ import annotations

import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

APP_ROOT = Path(__file__).resolve().parent.parent


def _remove_shortcuts() -> None:
    """Delete Folio and legacy Study Tracker shortcuts from Desktop and Start Menu."""
    vbs_script = (
        'Set sh = CreateObject("WScript.Shell")\n'
        'Set fso = CreateObject("Scripting.FileSystemObject")\n'
        'desktopDir = sh.SpecialFolders("Desktop")\n'
        'programsDir = sh.SpecialFolders("Programs")\n'
        'For Each p In Array(desktopDir & "\\Folio.lnk", desktopDir & "\\Study Tracker.lnk", programsDir & "\\Study Tracker.lnk")\n'
        "  If fso.FileExists(p) Then fso.DeleteFile(p)\n"
        "Next\n"
        'folioStart = programsDir & "\\Folio"\n'
        "If fso.FolderExists(folioStart) Then fso.DeleteFolder(folioStart, True)\n"
    )

    with tempfile.NamedTemporaryFile("w", suffix=".vbs", encoding="utf-8", delete=False) as tmp:
        tmp.write(vbs_script)
        tmp_path = Path(tmp.name)

    try:
        subprocess.run(["cscript.exe", "//nologo", str(tmp_path)], check=False)
    finally:
        tmp_path.unlink(missing_ok=True)


def _schedule_directory_cleanup(target_dir: Path) -> None:
    """Schedule deletion of target_dir after this uninstaller process exits."""
    cmd = f'ping 127.0.0.1 -n 3 >nul & rmdir /s /q "{target_dir}"'
    subprocess.Popen(
        ["cmd.exe", "/c", cmd],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


class FolioUninstallerApp(tk.Tk):
    """Clean Tkinter uninstaller with optional backup of personal study plans."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Desinstalar — Folio")
        self.geometry("480x310")
        self.resizable(False, False)
        self.configure(bg="#fdf1ee")

        self.backup_var = tk.BooleanVar(value=True)
        self._build_ui()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg="#230b04", height=74)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Desinstalar Folio",
            font=("Segoe UI", 16, "bold"),
            fg="#fdf1ee",
            bg="#230b04",
        ).place(x=24, y=14)
        tk.Label(
            header,
            text=f"Pasta instalada: {APP_ROOT}",
            font=("Segoe UI", 8),
            fg="#cdef7f",
            bg="#230b04",
        ).place(x=24, y=46)

        body = tk.Frame(self, bg="#fdf1ee", padx=24, pady=18)
        body.pack(fill="both", expand=True)

        tk.Label(
            body,
            text=(
                "Isso removerá os atalhos do Folio (Área de Trabalho e Menu Iniciar), "
                "o ambiente Python (.venv-win) e os arquivos do aplicativo."
            ),
            font=("Segoe UI", 9),
            fg="#230b04",
            bg="#fdf1ee",
            wraplength=430,
            justify="left",
        ).pack(anchor="w", pady=(0, 14))

        tk.Checkbutton(
            body,
            text="Salvar backup dos meus planos (data/ e docs/) na Área de Trabalho antes de remover",
            variable=self.backup_var,
            bg="#fdf1ee",
            fg="#230b04",
            activebackground="#fdf1ee",
            font=("Segoe UI", 9, "bold"),
            wraplength=410,
            justify="left",
        ).pack(anchor="w", pady=(0, 22))

        footer = tk.Frame(body, bg="#fdf1ee")
        footer.pack(fill="x", side="bottom")

        tk.Button(
            footer,
            text="Cancelar",
            command=self.destroy,
            bg="#fdf1ee",
            fg="#5c392d",
            relief="flat",
            padx=12,
            pady=7,
            cursor="hand2",
        ).pack(side="left")

        tk.Button(
            footer,
            text="Desinstalar Folio",
            command=self._run_uninstall,
            bg="#c62828",
            fg="#ffffff",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=16,
            pady=7,
            cursor="hand2",
        ).pack(side="right")

    def _run_uninstall(self) -> None:
        if sys.platform != "win32":
            messagebox.showerror("Sistema incompatível", "Este desinstalador é para Windows 11.")
            return

        if not messagebox.askyesno("Confirmar desinstalação", "Deseja realmente remover o Folio?"):
            return

        try:
            backup_note = ""
            if self.backup_var.get():
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
                if not desktop.exists():
                    desktop = Path(os.environ.get("USERPROFILE", str(Path.home())))
                backup_dir = desktop / f"Folio-Backup-{stamp}"
                backup_dir.mkdir(parents=True, exist_ok=True)
                for sub in ("data", "docs"):
                    src = APP_ROOT / sub
                    if src.exists():
                        shutil.copytree(src, backup_dir / sub, dirs_exist_ok=True)
                backup_note = f"\n\nBackup salvo em:\n{backup_dir}"

            _remove_shortcuts()
            startup_vbs = (
                Path(os.environ["APPDATA"])
                / "Microsoft"
                / "Windows"
                / "Start Menu"
                / "Programs"
                / "Startup"
                / "start_tracker_silent.vbs"
            )
            if startup_vbs.exists():
                startup_vbs.unlink()

            _schedule_directory_cleanup(APP_ROOT)
            messagebox.showinfo(
                "Folio desinstalado",
                f"O Folio foi removido com sucesso.{backup_note}",
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror("Erro ao desinstalar", str(exc))


if __name__ == "__main__":
    app = FolioUninstallerApp()
    app.mainloop()
