"""Graphical Windows 11 uninstaller for Folio — Plano de Estudos (Tkinter stdlib GUI)."""

from __future__ import annotations

import datetime
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # pragma: no cover - allow headless unit tests when Tk is unavailable
    tk = None  # type: ignore[assignment]
    messagebox = None  # type: ignore[assignment]

_TK_BASE = tk.Tk if tk is not None else object

APP_ROOT = Path(__file__).resolve().parent.parent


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


def _resolve_windows_desktop() -> Path:
    """Resolve the real Windows Desktop folder (supporting OneDrive Known Folder Move)."""
    if sys.platform == "win32":
        vbs_script = 'Set sh = CreateObject("WScript.Shell")\nWScript.Echo sh.SpecialFolders("Desktop")\n'
        with tempfile.NamedTemporaryFile("w", suffix=".vbs", encoding="utf-16", delete=False) as tmp:
            tmp.write(vbs_script)
            tmp_path = Path(tmp.name)
        try:
            res = subprocess.run(
                ["cscript.exe", "//nologo", str(tmp_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            out = (res.stdout or "").strip()
            if res.returncode == 0 and out and Path(out).exists():
                return Path(out)
        except Exception:
            pass
        finally:
            tmp_path.unlink(missing_ok=True)

    userprofile = Path(os.environ.get("USERPROFILE", str(Path.home())))
    for candidate in (userprofile / "Desktop", userprofile / "OneDrive" / "Desktop"):
        if candidate.exists():
            return candidate
    return userprofile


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

    with tempfile.NamedTemporaryFile("w", suffix=".vbs", encoding="utf-16", delete=False) as tmp:
        tmp.write(vbs_script)
        tmp_path = Path(tmp.name)

    try:
        subprocess.run(
            ["cscript.exe", "//nologo", str(tmp_path)],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    finally:
        tmp_path.unlink(missing_ok=True)


def _schedule_directory_cleanup(target_dir: Path) -> None:
    """Schedule deletion of target_dir after this uninstaller process exits."""
    cmd = f'ping 127.0.0.1 -n 3 >nul & rmdir /s /q "{target_dir}"'
    parent_cwd = str(target_dir.parent) if target_dir.parent.exists() else None
    subprocess.Popen(
        ["cmd.exe", "/c", cmd],
        cwd=parent_cwd,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


class FolioUninstallerApp(_TK_BASE):  # type: ignore[valid-type, misc]
    """Clean Tkinter uninstaller with optional backup of personal study plans."""

    def __init__(self) -> None:
        if tk is None:
            raise RuntimeError("Tkinter não está disponível neste ambiente.")
        _enable_windows_dpi_awareness()
        super().__init__()
        self.dpi_scale = max(1.0, float(self.winfo_fpixels("1i")) / 96.0)
        self.title("Desinstalar — Folio")
        self.geometry(f"{int(480 * self.dpi_scale)}x{int(310 * self.dpi_scale)}")
        self.resizable(False, False)
        self.configure(bg="#fdf1ee")

        self.backup_var = tk.BooleanVar(value=True)
        self._build_ui()

    def _build_ui(self) -> None:
        s = self.dpi_scale
        pad_x = int(24 * s)

        header = tk.Frame(self, bg="#230b04", padx=pad_x, pady=int(14 * s))
        header.pack(fill="x")

        tk.Label(
            header,
            text="Desinstalar Folio",
            font=("Segoe UI", 16, "bold"),
            fg="#fdf1ee",
            bg="#230b04",
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            header,
            text=f"Pasta instalada: {APP_ROOT}",
            font=("Segoe UI", 8),
            fg="#cdef7f",
            bg="#230b04",
            anchor="w",
        ).pack(anchor="w")

        body = tk.Frame(self, bg="#fdf1ee", padx=pad_x, pady=int(18 * s))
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
            wraplength=int(430 * s),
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
            wraplength=int(410 * s),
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
                desktop = _resolve_windows_desktop()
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

            messagebox.showinfo(
                "Folio desinstalado",
                f"O Folio foi removido com sucesso.{backup_note}",
            )
            _schedule_directory_cleanup(APP_ROOT)
            self.destroy()
        except Exception as exc:
            messagebox.showerror("Erro ao desinstalar", str(exc))


if __name__ == "__main__":
    _enable_windows_dpi_awareness()
    app = FolioUninstallerApp()
    app.mainloop()
