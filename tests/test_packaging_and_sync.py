"""Isolated tests for Windows installer/uninstaller, packaging scripts, and public sync audit."""

from __future__ import annotations

import codecs
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import desktop
from app.models import PlansIndex, ReferencesData, StudyData
from installer import install_gui, uninstall_gui
from scripts import build_exe, package_release

try:
    from scripts import sync_to_public
except ImportError:  # pragma: no cover - maintainer-only script excluded from folio-public
    sync_to_public = None  # type: ignore[assignment]


def test_has_existing_personal_data_detects_plans_and_starter_marker(tmp_path: Path) -> None:
    """Installer should treat either data/plans.json or legacy data/study_data.json as personal data."""
    assert install_gui.has_existing_personal_data(tmp_path) is False

    (tmp_path / "data").mkdir(parents=True)
    (tmp_path / "data" / "plans.json").write_text("{}", encoding="utf-8")
    assert install_gui.has_existing_personal_data(tmp_path) is True

    (tmp_path / "RELEASE_STARTER").write_text("starter\n", encoding="utf-8")
    assert install_gui.has_existing_personal_data(tmp_path) is False

    (tmp_path / "RELEASE_STARTER").unlink()
    (tmp_path / "data" / "plans.json").unlink()
    (tmp_path / "data" / "study_data.json").write_text("{}", encoding="utf-8")
    assert install_gui.has_existing_personal_data(tmp_path) is True


def test_write_starter_dataset_seeds_r1_layout_and_cleans_personal_state(tmp_path: Path) -> None:
    """Starter setup must seed data/plans.json + plan-001 and purge legacy/personal artifacts."""
    data_dir = tmp_path / "data"
    docs_dir = tmp_path / "docs"
    (data_dir / "plans" / "plan-999").mkdir(parents=True)
    (data_dir / ".backups" / "plan-999").mkdir(parents=True)
    docs_dir.mkdir(parents=True)

    # Plant legacy root files, backups, prefs, secrets, and personal changelog
    (data_dir / "study_data.json").write_text('{"old": true}', encoding="utf-8")
    (data_dir / "references_data.json").write_text('{"old": true}', encoding="utf-8")
    (data_dir / "ui_prefs.json").write_text('{"palette": "carmin"}', encoding="utf-8")
    (data_dir / ".backups" / "plan-999" / "snap.json").write_text("{}", encoding="utf-8")
    (data_dir / "plans" / "plan-999" / "study_data.json").write_text("{}", encoding="utf-8")
    (docs_dir / "PROGRESSO_ESTUDOS.md").write_text("legacy", encoding="utf-8")
    (docs_dir / "REFERENCIAS_E_METAS.md").write_text("legacy", encoding="utf-8")
    (docs_dir / "CHANGELOG_IA.md").write_text("personal history entry", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=123", encoding="utf-8")

    install_gui._write_starter_dataset(tmp_path)

    for legacy in (
        data_dir / "study_data.json",
        data_dir / "references_data.json",
        data_dir / "ui_prefs.json",
        data_dir / ".backups",
        data_dir / "plans" / "plan-999",
        docs_dir / "PROGRESSO_ESTUDOS.md",
        docs_dir / "REFERENCIAS_E_METAS.md",
        tmp_path / ".env",
    ):
        assert not legacy.exists(), f"Expected {legacy} to be removed"

    index = PlansIndex.model_validate_json((data_dir / "plans.json").read_text(encoding="utf-8"))
    assert index.active_plan_id == "plan-001"
    assert [p.id for p in index.plans] == ["plan-001"]

    plan_dir = data_dir / "plans" / "plan-001"
    StudyData.model_validate_json((plan_dir / "study_data.json").read_text(encoding="utf-8"))
    ReferencesData.model_validate_json((plan_dir / "references_data.json").read_text(encoding="utf-8"))
    assert (plan_dir / "PROGRESSO_ESTUDOS.md").exists()
    assert (plan_dir / "REFERENCIAS_E_METAS.md").exists()

    changelog = (docs_dir / "CHANGELOG_IA.md").read_text(encoding="utf-8")
    assert "personal history entry" not in changelog
    assert "Instalação inicial" in changelog


def test_copy_app_files_guards_self_copy_nested_target_and_starter_git(tmp_path: Path) -> None:
    """copy_app_files should skip same-dir copytree, reject nested dirs, and omit .git/dev files in starter mode."""
    src = tmp_path / "src"
    (src / ".git").mkdir(parents=True)
    (src / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (src / ".venv").mkdir()
    (src / ".venv" / "python").write_text("", encoding="utf-8")
    (src / "app").mkdir()
    (src / "app" / "main.py").write_text("# app\n", encoding="utf-8")
    (src / "scripts").mkdir()
    (src / "scripts" / "build_exe.py").write_text("# build\n", encoding="utf-8")
    dev_scripts = (
        "sync_to_public.py",
        "run_server.sh",
        "start_tracker_silent.vbs",
        "setup_windows_app.ps1",
        "setup_windows_app.py",
    )
    for dev_script in dev_scripts:
        (src / "scripts" / dev_script).write_text("# dev\n", encoding="utf-8")
    (src / "static").mkdir()
    (src / "static" / "index.html").write_text("<html></html>\n", encoding="utf-8")
    lab_prefix = "design-" + "lab"
    for ext in (".html", ".css", ".js"):
        (src / "static" / f"{lab_prefix}{ext}").write_text("/* lab */\n", encoding="utf-8")

    assert install_gui.copy_app_files(src, src, mode="starter") is False

    with pytest.raises(ValueError, match="dentro da própria pasta"):
        install_gui.copy_app_files(src, src / "nested", mode="starter")

    dst_starter = tmp_path / "dst_starter"
    assert install_gui.copy_app_files(src, dst_starter, mode="starter") is True
    assert (dst_starter / "app" / "main.py").exists()
    assert (dst_starter / "scripts" / "build_exe.py").exists()
    assert (dst_starter / "static" / "index.html").exists()
    assert not (dst_starter / ".git").exists()
    assert not (dst_starter / ".venv").exists()
    for dev_script in dev_scripts:
        assert not (dst_starter / "scripts" / dev_script).exists()
    for ext in (".html", ".css", ".js"):
        assert not (dst_starter / "static" / f"{lab_prefix}{ext}").exists()

    dst_migrate = tmp_path / "dst_migrate"
    assert install_gui.copy_app_files(src, dst_migrate, mode="migrate") is True
    assert (dst_migrate / ".git" / "HEAD").exists()


def test_run_checked_command_surfaces_stderr_in_ptbr() -> None:
    """Failed installer subprocesses should raise RuntimeError with captured stderr details."""
    with pytest.raises(RuntimeError, match=r"(?s)Falha pip teste.*boom-detail") as exc_info:
        install_gui._run_checked_command(
            [sys.executable, "-c", "import sys; sys.stderr.write('boom-detail\\n'); sys.exit(1)"],
            "Falha pip teste",
        )
    assert "Detalhes:" in str(exc_info.value)


def test_resolve_windows_desktop_prefers_cscript_and_onedrive_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Uninstaller should resolve Windows Shell Desktop (OneDrive-compatible) with safe fallbacks."""
    onedrive_desk = tmp_path / "OneDrive" / "Desktop"
    onedrive_desk.mkdir(parents=True)

    monkeypatch.setattr(uninstall_gui.sys, "platform", "win32")
    monkeypatch.setattr(
        uninstall_gui.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=str(onedrive_desk) + "\n"),
    )
    assert uninstall_gui._resolve_windows_desktop() == onedrive_desk

    monkeypatch.setattr(uninstall_gui.sys, "platform", "linux")
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert uninstall_gui._resolve_windows_desktop() == onedrive_desk


def test_package_release_creates_clean_r1_zip_without_leaks(tmp_path: Path) -> None:
    """package_release must emit R1 plan-001 layout and exclude dev scripts, experimental lab assets, and leaks."""
    repo = tmp_path / "repo"
    for rel_dir in ("app", "installer", "static", "scripts", ".agents/rules", "docs"):
        (repo / rel_dir).mkdir(parents=True, exist_ok=True)

    for rel_file in package_release.INCLUDE_FILES:
        (repo / rel_file).write_text(f"# {rel_file}\n", encoding="utf-8")

    (repo / "app" / "main.py").write_text("# app\n", encoding="utf-8")
    (repo / "installer" / "install_gui.py").write_text("# installer\n", encoding="utf-8")
    (repo / "static" / "index.html").write_text("<html></html>\n", encoding="utf-8")
    (repo / "static" / ("design-" + "lab.html")).write_text("secret lab\n", encoding="utf-8")
    (repo / "scripts" / "generate_icon.py").write_text("# icon\n", encoding="utf-8")
    (repo / "scripts" / "sync_to_public.py").write_text("# sync\n", encoding="utf-8")
    (repo / "scripts" / "run_server.sh").write_text(
        'APP_DIR="' + "/home/" + 'israel/tracker"\n', encoding="utf-8"
    )
    (repo / "scripts" / "start_tracker_silent.vbs").write_text(
        '"' + "/home/" + 'israel/tracker/scripts/run_server.sh"\n', encoding="utf-8"
    )
    (repo / "scripts" / "setup_windows_app.ps1").write_text("# ps1\n", encoding="utf-8")
    (repo / "scripts" / "setup_windows_app.py").write_text("# py\n", encoding="utf-8")
    (repo / ".agents" / "rules" / "folio-operator.md").write_text("# rule\n", encoding="utf-8")
    (repo / "docs" / "GUIA_NOTEBOOKLM.md").write_text("# guia\n", encoding="utf-8")
    (repo / "docs" / "TUTORIAL.md").write_text("# tutorial\n", encoding="utf-8")
    (repo / "docs" / "CHANGELOG_IA.md").write_text("PERSONAL SECRET LOG\n", encoding="utf-8")

    zip_path = package_release.build_starter_release(root=repo)
    assert zip_path.exists()

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        prefix = "Folio-Windows-Starter/"
        assert f"{prefix}data/plans.json" in names
        assert f"{prefix}data/plans/plan-001/study_data.json" in names
        assert f"{prefix}data/plans/plan-001/references_data.json" in names
        assert f"{prefix}data/plans/plan-001/PROGRESSO_ESTUDOS.md" in names
        assert f"{prefix}data/plans/plan-001/REFERENCIAS_E_METAS.md" in names
        assert f"{prefix}RELEASE_STARTER" in names
        assert f"{prefix}static/app_icon.ico" in names

        # Legacy root mirrors and dev/personal artifacts must be absent
        assert f"{prefix}data/study_data.json" not in names
        for excluded in (
            "sync_to_public.py",
            "run_server.sh",
            "start_tracker_silent.vbs",
            "setup_windows_app.ps1",
            "setup_windows_app.py",
            "design-" + "lab",
        ):
            assert not any(excluded in n for n in names), f"Unexpected entry containing {excluded}"

        changelog = zf.read(f"{prefix}docs/CHANGELOG_IA.md").decode("utf-8")
        assert "PERSONAL SECRET LOG" not in changelog

        leak_token = "/home/" + "israel"
        for name in names:
            if name.endswith(".ico"):
                continue
            assert leak_token not in zf.read(name).decode("utf-8", errors="ignore")

        PlansIndex.model_validate_json(zf.read(f"{prefix}data/plans.json").decode("utf-8"))
        StudyData.model_validate_json(zf.read(f"{prefix}data/plans/plan-001/study_data.json").decode("utf-8"))


def test_build_exe_command_includes_google_genai_and_skips_installed_pyinstaller(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """build_exe should bundle google.genai and avoid redundant pip installs when PyInstaller exists."""
    cmd = build_exe.build_pyinstaller_command(tmp_path, tmp_path / "static" / "app_icon.ico")
    joined = " ".join(cmd)
    assert "--hidden-import google.genai" in joined
    assert "--collect-submodules google.genai" in joined
    assert "--collect-submodules uvicorn" in joined
    assert "--hidden-import uvicorn.loops.asyncio" in joined
    assert "--paths" in joined
    assert "--collect-all webview" in joined

    calls: list[list[str]] = []
    monkeypatch.setattr(build_exe.subprocess, "run", lambda argv, **kwargs: calls.append(argv))
    monkeypatch.setattr(build_exe.importlib.util, "find_spec", lambda name: object())
    build_exe.ensure_pyinstaller()
    assert calls == []

    monkeypatch.setattr(build_exe.importlib.util, "find_spec", lambda name: None)
    build_exe.ensure_pyinstaller()
    assert len(calls) == 1
    assert "pyinstaller" in calls[0]


@pytest.mark.skipif(sync_to_public is None, reason="maintainer-only sync_to_public script")
def test_audit_public_repo_flags_leaks_and_runtime_artifacts_but_allows_demo_keys(tmp_path: Path) -> None:
    """audit_public_repo must detect real secrets, local paths, and runtime dirs without false positives."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text(
        'k1 = "sk-ant-demo-key-4321"\n'
        'k2 = "sk-proj-demo-key-7788"\n'
        'ident = "my-task-long-kebab-case-identifier"\n',
        encoding="utf-8",
    )
    assert sync_to_public.audit_public_repo(tmp_path) == []

    # Probe real leaks constructed dynamically so this file stays clean in folio-public
    (tmp_path / "leak_path.txt").write_text("/home/" + "israel/tracker", encoding="utf-8")
    (tmp_path / "leak_ant.txt").write_text("sk-ant-" + "a" * 24, encoding="utf-8")
    (tmp_path / "leak_oai.txt").write_text("sk-proj-" + "b" * 28, encoding="utf-8")
    (tmp_path / "data" / ".backups" / "plan-001").mkdir(parents=True)
    (tmp_path / "data" / ".backups" / "plan-001" / "snap.json").write_text("{}", encoding="utf-8")
    (tmp_path / "data" / "ui_prefs.json").write_text("{}", encoding="utf-8")
    (tmp_path / ".env").write_text("KEY=secret\n", encoding="utf-8")

    findings = sync_to_public.audit_public_repo(tmp_path)
    joined = "\n".join(findings)
    assert "leak_path.txt" in joined
    assert "leak_ant.txt" in joined
    assert "leak_oai.txt" in joined
    assert "data/.backups" in joined
    assert "data/ui_prefs.json" in joined
    assert ".env" in joined


@pytest.mark.skipif(sync_to_public is None, reason="maintainer-only sync_to_public script")
def test_sync_to_public_main_syncs_all_tests_and_cleans_stale_runtime_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """sync_to_public.main should copy all test files and wipe stale runtime plans/backups/prefs."""
    src_root = tmp_path / "src"
    pub_root = tmp_path / "pub"

    for d in ("app", "installer", ".agents/rules", "static", "scripts", "tests", "docs"):
        (src_root / d).mkdir(parents=True, exist_ok=True)
    for f in sync_to_public.SYNC_FILES:
        (src_root / f).write_text(f"# {f}\n", encoding="utf-8")
    (src_root / "app" / "main.py").write_text("# app\n", encoding="utf-8")
    (src_root / "installer" / "install_gui.py").write_text("# inst\n", encoding="utf-8")
    (src_root / ".agents" / "rules" / "folio-operator.md").write_text("# rule\n", encoding="utf-8")
    (src_root / "static" / "index.html").write_text("<html></html>\n", encoding="utf-8")
    (src_root / "static" / ("design-" + "lab.html")).write_text("ignored\n", encoding="utf-8")
    (src_root / "scripts" / "build_exe.py").write_text("# build\n", encoding="utf-8")
    (src_root / "scripts" / "sync_to_public.py").write_text("# excluded\n", encoding="utf-8")
    (src_root / "tests" / "test_api.py").write_text("# api tests\n", encoding="utf-8")
    (src_root / "tests" / "test_packaging_and_sync.py").write_text("# pkg tests\n", encoding="utf-8")
    (src_root / "tests" / "__pycache__").mkdir()
    (src_root / "tests" / "__pycache__" / "x.pyc").write_bytes(b"\x00")
    (src_root / "docs" / "GUIA_NOTEBOOKLM.md").write_text("# guia\n", encoding="utf-8")
    (src_root / "docs" / "TUTORIAL.md").write_text("# tutorial\n", encoding="utf-8")

    # Seed stale runtime state in pub_root that must be cleaned by sync
    (pub_root / "data" / "plans" / "plan-001").mkdir(parents=True)
    (pub_root / "data" / "plans" / "plan-001" / "study_data.json").write_text("{}", encoding="utf-8")
    (pub_root / "data" / ".backups" / "plan-001").mkdir(parents=True)
    (pub_root / "data" / ".backups" / "plan-001" / "snap.json").write_text("{}", encoding="utf-8")
    (pub_root / "data" / "plans.json").write_text("{}", encoding="utf-8")
    (pub_root / "data" / "ui_prefs.json").write_text("{}", encoding="utf-8")
    (pub_root / ".env").write_text("SECRET=1\n", encoding="utf-8")

    monkeypatch.setattr(sync_to_public, "SOURCE_ROOT", src_root)
    monkeypatch.setattr(sync_to_public, "PUBLIC_ROOT", pub_root)

    sync_to_public.main()

    assert (pub_root / "tests" / "test_api.py").exists()
    assert (pub_root / "tests" / "test_packaging_and_sync.py").exists()
    assert not (pub_root / "tests" / "__pycache__").exists()
    assert not (pub_root / "scripts" / "sync_to_public.py").exists()
    assert not (pub_root / "static" / ("design-" + "lab.html")).exists()
    assert not (pub_root / "data" / "plans").exists()
    assert not (pub_root / "data" / ".backups").exists()
    assert not (pub_root / "data" / "plans.json").exists()
    assert not (pub_root / "data" / "ui_prefs.json").exists()
    assert not (pub_root / ".env").exists()
    assert (pub_root / "data" / "study_data.json").exists()
    assert sync_to_public.audit_public_repo(pub_root) == []


def test_uninstall_cleanup_uses_parent_cwd_and_runs_after_dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """_schedule_directory_cleanup must use parent cwd and run after messagebox.showinfo before destroy()."""
    target_dir = tmp_path / "João" / "Folio"
    target_dir.mkdir(parents=True)

    popen_calls: list[tuple[list[str], dict[str, object]]] = []
    monkeypatch.setattr(
        uninstall_gui.subprocess,
        "Popen",
        lambda argv, **kwargs: popen_calls.append((argv, kwargs)),
    )

    uninstall_gui._schedule_directory_cleanup(target_dir)
    assert len(popen_calls) == 1
    assert popen_calls[0][1]["cwd"] == str(target_dir.parent)
    assert f'rmdir /s /q "{target_dir}"' in popen_calls[0][0][2]

    missing_parent_target = tmp_path / "missing-parent" / "Folio"
    uninstall_gui._schedule_directory_cleanup(missing_parent_target)
    assert popen_calls[1][1]["cwd"] is None

    events: list[str] = []
    monkeypatch.setattr(uninstall_gui.sys, "platform", "win32")
    monkeypatch.setattr(uninstall_gui, "APP_ROOT", target_dir)
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    monkeypatch.setattr(uninstall_gui, "_remove_shortcuts", lambda: events.append("remove_shortcuts"))
    monkeypatch.setattr(
        uninstall_gui,
        "_schedule_directory_cleanup",
        lambda p: events.append(f"schedule_cleanup:{p}"),
    )
    monkeypatch.setattr(
        uninstall_gui,
        "messagebox",
        SimpleNamespace(
            askyesno=lambda *a, **kw: events.append("askyesno") or True,
            showinfo=lambda *a, **kw: events.append("showinfo"),
            showerror=lambda *a, **kw: events.append("showerror"),
        ),
    )

    dummy_app = SimpleNamespace(
        backup_var=SimpleNamespace(get=lambda: False),
        destroy=lambda: events.append("destroy"),
    )
    uninstall_gui.FolioUninstallerApp._run_uninstall(dummy_app)

    assert events == [
        "askyesno",
        "remove_shortcuts",
        "showinfo",
        f"schedule_cleanup:{target_dir}",
        "destroy",
    ]


def test_vbs_scripts_use_utf16_bom_for_non_ascii_portuguese_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """All temporary .vbs files for cscript.exe must be written as UTF-16 with BOM for accented paths."""
    accented_dir = tmp_path / "Área de Trabalho" / "João" / "Física"
    accented_dir.mkdir(parents=True)
    captured_vbs: list[tuple[bytes, str]] = []

    def fake_run(argv, **kwargs):
        vbs_path = Path(argv[2])
        raw = vbs_path.read_bytes()
        captured_vbs.append((raw, raw.decode("utf-16")))
        return SimpleNamespace(returncode=0, stdout="")

    # 1. app/desktop.py
    monkeypatch.setattr(desktop.subprocess, "run", fake_run)
    desktop._create_exe_desktop_shortcut(accented_dir / "Folio.exe", accented_dir)

    # 2. installer/install_gui.py
    monkeypatch.setattr(install_gui.subprocess, "run", fake_run)
    install_gui._create_windows_shortcuts(
        accented_dir / ".venv-win" / "Scripts" / "pythonw.exe",
        accented_dir,
        accented_dir / "static" / "app_icon.ico",
        create_desktop=True,
    )

    # 3 & 4. installer/uninstall_gui.py
    monkeypatch.setattr(uninstall_gui.sys, "platform", "win32")
    monkeypatch.setattr(uninstall_gui.subprocess, "run", fake_run)
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    uninstall_gui._resolve_windows_desktop()
    uninstall_gui._remove_shortcuts()

    assert len(captured_vbs) == 4
    for raw, decoded in captured_vbs:
        assert raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
        assert "WScript.Shell" in decoded

    assert str(accented_dir) in captured_vbs[0][1]
    assert str(accented_dir) in captured_vbs[1][1]


def test_desktop_windowed_stdio_guard_and_headless_helpers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windowed PyInstaller runs (stdout/stderr=None) must safely configure uvicorn and log errors."""
    import uvicorn

    monkeypatch.setattr(desktop.sys, "stdout", None)
    monkeypatch.setattr(desktop.sys, "stderr", None)
    desktop._ensure_stdio_streams()
    try:
        assert desktop.sys.stdout is not None
        assert desktop.sys.stderr is not None
        # Windows CRT reports 'nul' as FILE_TYPE_CHAR (isatty() -> True on Python <= 3.12);
        # verify the method exists and returns a bool without crashing.
        assert isinstance(desktop.sys.stdout.isatty(), bool)
        assert isinstance(desktop.sys.stderr.isatty(), bool)
        desktop.sys.stdout.write("")
        desktop.sys.stderr.write("")
        cfg = uvicorn.Config(
            "app.main:app",
            host=desktop.HOST,
            port=8000,
            log_config=None,
            log_level="warning",
            access_log=False,
            use_colors=False,
        )
        assert cfg.log_config is None
    finally:
        if desktop.sys.stdout is not None:
            desktop.sys.stdout.close()
        if desktop.sys.stderr is not None:
            desktop.sys.stderr.close()

    monkeypatch.delenv("FOLIO_HEADLESS", raising=False)
    assert desktop._is_headless_mode() is False
    monkeypatch.setenv("FOLIO_HEADLESS", "1")
    assert desktop._is_headless_mode() is True

    log_file = tmp_path / "startup.log"
    monkeypatch.setenv("FOLIO_STARTUP_LOG", str(log_file))
    try:
        raise RuntimeError("boom-startup")
    except RuntimeError as exc:
        desktop._log_startup_error(exc)
    assert "boom-startup" in log_file.read_text(encoding="utf-8")
