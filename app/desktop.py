"""Native desktop launcher for AI-Guided Study Tracker using pywebview (Edge WebView2 on Windows 11)."""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

import uvicorn

HOST = "127.0.0.1"
PREFERRED_PORT = 8000
_WINDOW_HWND: int | None = None
_PENDING_THEME: tuple[str, str, bool] = ("#fdf1ee", "#230b04", False)


def _parse_css_color_to_colorref(color_str: str) -> int | None:
    """Convert '#rrggbb' or 'rgb(r, g, b)' to Win32 COLORREF (0x00BBGGRR)."""
    text = color_str.strip()
    hex_match = re.match(r"^#([0-9a-fA-F]{6})$", text)
    if hex_match:
        val = hex_match.group(1)
        r, g, b = int(val[0:2], 16), int(val[2:4], 16), int(val[4:6], 16)
        return (b << 16) | (g << 8) | r

    rgb_match = re.match(r"^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", text)
    if rgb_match:
        r, g, b = int(rgb_match.group(1)), int(rgb_match.group(2)), int(rgb_match.group(3))
        return (b << 16) | (g << 8) | r
    return None


def apply_windows_titlebar_theme(bg_color: str, text_color: str, is_dark: bool) -> None:
    """Paint the native Windows 11 title bar to match the active Folio palette and mode."""
    global _PENDING_THEME
    _PENDING_THEME = (bg_color, text_color, is_dark)
    if sys.platform != "win32" or not _WINDOW_HWND:
        return

    try:
        import ctypes

        dwmapi = ctypes.windll.dwmapi
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        DWMWA_CAPTION_COLOR = 35
        DWMWA_TEXT_COLOR = 36

        dark_val = ctypes.c_int(1 if is_dark else 0)
        dwmapi.DwmSetWindowAttribute(
            _WINDOW_HWND, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(dark_val), ctypes.sizeof(dark_val)
        )

        bg_ref = _parse_css_color_to_colorref(bg_color)
        if bg_ref is not None:
            c_bg = ctypes.c_uint(bg_ref)
            dwmapi.DwmSetWindowAttribute(
                _WINDOW_HWND, DWMWA_CAPTION_COLOR, ctypes.byref(c_bg), ctypes.sizeof(c_bg)
            )

        text_ref = _parse_css_color_to_colorref(text_color)
        if text_ref is not None:
            c_txt = ctypes.c_uint(text_ref)
            dwmapi.DwmSetWindowAttribute(
                _WINDOW_HWND, DWMWA_TEXT_COLOR, ctypes.byref(c_txt), ctypes.sizeof(c_txt)
            )
    except Exception:
        pass


def pick_available_port(host: str = HOST, preferred_port: int = PREFERRED_PORT) -> int:
    """Return preferred_port if free so localStorage origin stays stable; otherwise pick any free port."""
    if preferred_port > 0:
        # Always bind on a fresh socket — calling bind() after connect_ex() on the same socket raises WSAEINVAL on Windows
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as binder:
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    binder.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                binder.bind((host, preferred_port))
        except OSError:
            pass
        else:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.settimeout(0.2)
                if probe.connect_ex((host, preferred_port)) != 0:
                    return preferred_port

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as ephemeral:
        ephemeral.bind((host, 0))
        return int(ephemeral.getsockname()[1])


def wait_for_server(host: str, port: int, timeout_seconds: float = 10.0) -> bool:
    """Poll the local TCP port until uvicorn starts accepting connections."""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            if sock.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.05)
    return False


def _default_documents_folio_dir() -> Path:
    """Suggest a clean Documents/Folio folder (avoiding cluttering Downloads)."""
    userprofile = Path(os.environ.get("USERPROFILE", str(Path.home())))
    docs = userprofile / "Documents"
    if docs.exists():
        return docs / "Folio"
    return userprofile / "Folio"


def _create_exe_desktop_shortcut(exe_path: Path, workspace_dir: Path) -> None:
    """Create a Windows Desktop shortcut pointing to Folio.exe."""
    vbs = (
        'Set sh = CreateObject("WScript.Shell")\n'
        'dst = sh.SpecialFolders("Desktop") & "\\Folio.lnk"\n'
        'Set sc = sh.CreateShortcut(dst)\n'
        f'sc.TargetPath = "{exe_path}"\n'
        f'sc.WorkingDirectory = "{workspace_dir}"\n'
        f'sc.IconLocation = "{exe_path},0"\n'
        'sc.Description = "Folio — Plano de Estudos integrado ao NotebookLM"\n'
        "sc.Save\n"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".vbs", encoding="utf-16", delete=False) as tmp:
        tmp.write(vbs)
        tmp_path = Path(tmp.name)
    try:
        subprocess.run(["cscript.exe", "//nologo", str(tmp_path)], check=False)
    finally:
        tmp_path.unlink(missing_ok=True)


def _prompt_frozen_workspace_dir(exe_dir: Path) -> Path:
    """Ask first-time Folio.exe users where to keep their plans (remembered in LocalAppData)."""
    local_app = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Folio"
    config_file = local_app / "workspace.json"

    # 1. Portable mode: if data/plans.json or legacy data/study_data.json already sits next to Folio.exe, use it immediately
    if (exe_dir / "data" / "plans.json").exists() or (exe_dir / "data" / "study_data.json").exists():
        return exe_dir

    # 2. Remembered workspace from a previous first-run selection
    if config_file.exists():
        try:
            saved = json.loads(config_file.read_text(encoding="utf-8"))
            chosen = Path(saved.get("workspace_dir", ""))
            if chosen and chosen.exists():
                return chosen
        except Exception:
            pass

    # 3. First launch (e.g., user ran Folio.exe straight from Downloads): show clean folder picker
    import tkinter as tk
    from tkinter import filedialog

    default_dir = _default_documents_folio_dir()
    in_downloads = "downloads" in str(exe_dir).lower()
    result: dict[str, object] = {"dir": None, "shortcut": False, "copy_exe": False}

    root = tk.Tk()
    root.title("Folio — Escolha onde salvar seus planos")
    root.geometry("520x300")
    root.resizable(False, False)
    root.configure(bg="#fdf1ee")

    header = tk.Frame(root, bg="#230b04", height=68)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(
        header,
        text="Bem-vindo ao Folio",
        font=("Segoe UI", 15, "bold"),
        fg="#fdf1ee",
        bg="#230b04",
    ).place(x=22, y=12)
    tk.Label(
        header,
        text="Escolha onde guardar seus planos de estudos (data/, docs/ e regras de IA)",
        font=("Segoe UI", 8),
        fg="#cdef7f",
        bg="#230b04",
    ).place(x=22, y=42)

    body = tk.Frame(root, bg="#fdf1ee", padx=22, pady=16)
    body.pack(fill="both", expand=True)

    path_var = tk.StringVar(value=str(default_dir))
    copy_var = tk.BooleanVar(value=in_downloads)
    shortcut_var = tk.BooleanVar(value=True)

    tk.Label(
        body,
        text="Pasta dos seus planos de estudos:",
        font=("Segoe UI", 9, "bold"),
        fg="#230b04",
        bg="#fdf1ee",
    ).pack(anchor="w")

    row = tk.Frame(body, bg="#fdf1ee")
    row.pack(fill="x", pady=(4, 12))
    tk.Entry(
        row,
        textvariable=path_var,
        font=("Segoe UI", 9),
        bg="#ffffff",
        fg="#230b04",
        relief="solid",
        bd=1,
    ).pack(side="left", fill="x", expand=True, ipady=4)

    def _browse() -> None:
        picked = filedialog.askdirectory(initialdir=path_var.get())
        if picked:
            path_var.set(picked)

    tk.Button(
        row,
        text="Escolher...",
        command=_browse,
        bg="#ffffff",
        fg="#230b04",
        relief="solid",
        bd=1,
        padx=10,
        cursor="hand2",
    ).pack(side="left", padx=(8, 0))

    tk.Checkbutton(
        body,
        text="Copiar o Folio.exe para essa pasta (evita deixar arquivos em Downloads)",
        variable=copy_var,
        bg="#fdf1ee",
        fg="#230b04",
        activebackground="#fdf1ee",
        font=("Segoe UI", 9),
    ).pack(anchor="w")

    tk.Checkbutton(
        body,
        text="Criar atalho 'Folio' na Área de Trabalho",
        variable=shortcut_var,
        bg="#fdf1ee",
        fg="#230b04",
        activebackground="#fdf1ee",
        font=("Segoe UI", 9),
    ).pack(anchor="w", pady=(2, 14))

    footer = tk.Frame(body, bg="#fdf1ee")
    footer.pack(fill="x", side="bottom")

    def _confirm() -> None:
        result["dir"] = Path(path_var.get().strip() or str(default_dir)).resolve()
        result["copy_exe"] = copy_var.get()
        result["shortcut"] = shortcut_var.get()
        root.destroy()

    def _cancel() -> None:
        root.destroy()

    tk.Button(
        footer,
        text="Cancelar",
        command=_cancel,
        bg="#fdf1ee",
        fg="#5c392d",
        relief="flat",
        padx=12,
        pady=6,
        cursor="hand2",
    ).pack(side="left")

    tk.Button(
        footer,
        text="Começar a usar o Folio",
        command=_confirm,
        bg="#e34b22",
        fg="#ffffff",
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        padx=16,
        pady=7,
        cursor="hand2",
    ).pack(side="right")

    root.mainloop()

    chosen_dir = result["dir"]
    if not isinstance(chosen_dir, Path):
        raise SystemExit(0)

    chosen_dir.mkdir(parents=True, exist_ok=True)
    local_app.mkdir(parents=True, exist_ok=True)
    config_file.write_text(
        json.dumps({"workspace_dir": str(chosen_dir)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    exe_target = Path(sys.executable).resolve()
    if result["copy_exe"] and exe_target.parent != chosen_dir:
        copied_exe = chosen_dir / exe_target.name
        try:
            shutil.copy2(exe_target, copied_exe)
            exe_target = copied_exe
        except Exception:
            pass

    if result["shortcut"] and sys.platform == "win32":
        _create_exe_desktop_shortcut(exe_target, chosen_dir)

    return chosen_dir


def _ensure_stdio_streams() -> None:
    """Ensure sys.stdout and sys.stderr are valid streams in PyInstaller --windowed and pythonw.exe runs."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _is_headless_mode() -> bool:
    """Return True when FOLIO_HEADLESS is explicitly enabled (used by CI smoke tests)."""
    return os.getenv("FOLIO_HEADLESS", "").strip().lower() in {"1", "true", "yes"}


def _log_startup_error(exc: BaseException) -> None:
    """Persist startup tracebacks when FOLIO_STARTUP_LOG is configured or when running frozen."""
    log_env = os.getenv("FOLIO_STARTUP_LOG", "").strip()
    if log_env:
        log_path = Path(log_env)
    elif getattr(sys, "frozen", False):
        data_dir = os.getenv("FOLIO_DATA_DIR", "").strip()
        base = Path(data_dir) if data_dir else Path(sys.executable).resolve().parent
        log_path = base / "folio_startup_error.log"
    else:
        return

    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        details = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        log_path.write_text(details, encoding="utf-8")
    except Exception:
        pass


def main() -> None:
    """Start FastAPI in a background thread, show native window, and exit cleanly on window close."""
    _ensure_stdio_streams()
    try:
        _run_desktop_app()
    except SystemExit as exc:
        if exc.code not in (None, 0):
            _log_startup_error(exc)
        raise
    except BaseException as exc:
        _log_startup_error(exc)
        raise


def _run_desktop_app() -> None:
    """Internal desktop bootstrap sequence."""
    if sys.platform == "win32":
        # Give Folio its own Windows 11 taskbar identity instead of grouping under Python
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Folio.StudyTracker.Desktop")
        except Exception:
            pass

    if getattr(sys, "frozen", False) and not os.getenv("FOLIO_DATA_DIR"):
        workspace_dir = _prompt_frozen_workspace_dir(Path(sys.executable).resolve().parent)
        os.environ["FOLIO_DATA_DIR"] = str(workspace_dir)

    import webview
    from app.main import BASE_DIR, STATIC_DIR, app as fastapi_app, register_window_theme_callback

    register_window_theme_callback(apply_windows_titlebar_theme)

    port = pick_available_port(HOST, PREFERRED_PORT)
    config = uvicorn.Config(
        fastapi_app,
        host=HOST,
        port=port,
        log_config=None,
        log_level="warning",
        access_log=False,
        use_colors=False,
    )
    server = uvicorn.Server(config)

    # Run uvicorn in a background thread; disable signal handlers because it is not the main thread
    server.install_signal_handlers = lambda: None  # type: ignore[method-assign]
    server_errors: list[BaseException] = []

    def _run_server() -> None:
        try:
            server.run()
        except BaseException as exc:
            server_errors.append(exc)
            _log_startup_error(exc)

    server_thread = threading.Thread(target=_run_server, name="study-tracker-uvicorn", daemon=True)
    server_thread.start()

    if not wait_for_server(HOST, port):
        server.should_exit = True
        if server_errors:
            raise RuntimeError(
                f"Study Tracker backend crashed during startup: {server_errors[0]}"
            ) from server_errors[0]
        raise RuntimeError(f"Study Tracker backend failed to start on http://{HOST}:{port}")

    # Persist WebView2 storage locally so selected palette, dark/light mode, and glass prefs survive restarts
    storage_dir = Path(BASE_DIR) / ".webview_profile"
    storage_dir.mkdir(parents=True, exist_ok=True)

    window = webview.create_window(
        title="Folio — Plano de Estudos",
        url=f"http://{HOST}:{port}",
        width=1260,
        height=840,
        min_size=(760, 560),
        background_color="#fdf1ee",
    )

    if _is_headless_mode():
        # CI smoke-test mode: keep the real frozen FastAPI server alive without requiring a GUI desktop session
        try:
            while server_thread.is_alive():
                server_thread.join(timeout=0.5)
        except KeyboardInterrupt:
            pass
        finally:
            server.should_exit = True
            server_thread.join(timeout=2.5)
        return

    def _on_closed() -> None:
        server.should_exit = True

    window.events.closed += _on_closed

    # On Windows, apply the custom Folio .ico and native DWM title bar colors to the HWND
    def _apply_windows_chrome() -> None:
        global _WINDOW_HWND
        if sys.platform != "win32":
            return
        ico_path = Path(STATIC_DIR) / "app_icon.ico"
        if not ico_path.exists() and not getattr(sys, "frozen", False):
            try:
                from scripts.generate_icon import generate_ico_file

                generate_ico_file(ico_path)
            except Exception:
                ico_path = None
        try:
            import ctypes

            user32 = ctypes.windll.user32
            # Give WebView2 a brief moment to register its native window title
            for _ in range(30):
                hwnd = user32.FindWindowW(None, "Folio — Plano de Estudos")
                if hwnd:
                    _WINDOW_HWND = hwnd
                    if ico_path is not None and ico_path.exists():
                        IMAGE_ICON = 1
                        LR_LOADFROMFILE = 0x00000010
                        WM_SETICON = 0x0080
                        hicon_big = user32.LoadImageW(0, str(ico_path), IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
                        hicon_small = user32.LoadImageW(0, str(ico_path), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                        if hicon_big:
                            user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
                        if hicon_small:
                            user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)
                    # Apply the currently active palette/mode theme to the Windows 11 title bar
                    apply_windows_titlebar_theme(*_PENDING_THEME)
                    break
                time.sleep(0.1)
        except Exception:
            pass

    if sys.platform == "win32":
        threading.Thread(target=_apply_windows_chrome, daemon=True).start()

    try:
        gui_backend = "edgechromium" if sys.platform == "win32" else None
        webview.start(
            gui=gui_backend,
            private_mode=False,
            storage_path=str(storage_dir),
            debug=bool(os.getenv("STUDY_TRACKER_DEBUG")),
        )
    finally:
        # Ensure backend shuts down immediately when the desktop window closes
        server.should_exit = True
        server_thread.join(timeout=2.5)


if __name__ == "__main__":
    main()
