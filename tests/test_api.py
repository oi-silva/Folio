"""Automated API and persistence tests for the AI-Guided Study Tracker."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import desktop, main, md_generator


SAMPLE_DATA = {
    "meta": {
        "project_name": "Plano de Estudos",
        "last_updated": "2026-11-27T10:00:00",
        "pomodoro_minutes": 25,
    },
    "days": [
        {
            "date": "2026-11-26",
            "hidden": False,
            "comments": "Bom avanço inicial.",
            "tasks": [
                {
                    "id": "t-001",
                    "title": "Revisar conceitos base",
                    "description": "Explicar sem consultar notas.",
                    "status": "done",
                    "time_spent_minutes": 25,
                }
            ],
        },
        {
            "date": "2026-11-27",
            "hidden": False,
            "comments": "",
            "tasks": [
                {
                    "id": "t-002",
                    "title": "Praticar exercícios",
                    "description": "",
                    "status": "pending",
                    "time_spent_minutes": 0,
                }
            ],
        },
    ],
}


@pytest.fixture()
def isolated_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, Path]:
    """Point backend file paths at an isolated temporary directory."""
    data_dir = tmp_path / "data"
    docs_dir = tmp_path / "docs"
    data_dir.mkdir()
    docs_dir.mkdir()

    data_file = data_dir / "study_data.json"
    references_file = data_dir / "references_data.json"
    ui_prefs_file = data_dir / "ui_prefs.json"
    plans_index_file = data_dir / "plans.json"
    plans_dir = data_dir / "plans"
    progress_file = docs_dir / "PROGRESSO_ESTUDOS.md"
    references_md_file = docs_dir / "REFERENCIAS_E_METAS.md"
    guide_file = docs_dir / "GUIA_NOTEBOOKLM.md"
    rules_file = tmp_path / "AGENT_RULES.md"
    env_file = tmp_path / ".env"

    data_file.write_text(json.dumps(SAMPLE_DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    progress_file.write_text("# Progresso de Estudos — Plano de Estudos\n", encoding="utf-8")
    guide_file.write_text("# Guia de Operação para NotebookLM\n", encoding="utf-8")
    rules_file.write_text("# AGENT_RULES\n", encoding="utf-8")

    monkeypatch.setattr(main, "DATA_FILE", data_file)
    monkeypatch.setattr(main, "REFERENCES_FILE", references_file)
    monkeypatch.setattr(main, "UI_PREFS_FILE", ui_prefs_file)
    monkeypatch.setattr(main, "PLANS_INDEX_FILE", plans_index_file)
    monkeypatch.setattr(main, "PLANS_DIR", plans_dir)
    monkeypatch.setattr(main, "PROGRESS_MD_FILE", progress_file)
    monkeypatch.setattr(main, "REFERENCES_MD_FILE", references_md_file)
    monkeypatch.setattr(main, "NOTEBOOKLM_GUIDE_FILE", guide_file)
    monkeypatch.setattr(main, "AGENT_RULES_FILE", rules_file)
    monkeypatch.setattr(main, "ENV_FILE", env_file)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("AI_SUMMARY_PROVIDER", raising=False)

    return TestClient(main.app), tmp_path


def test_serve_index_html(isolated_client: tuple[TestClient, Path]) -> None:
    """GET / should return the vanilla frontend HTML."""
    client, _ = isolated_client
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Folio" in response.text


def test_get_data_returns_valid_schema(isolated_client: tuple[TestClient, Path]) -> None:
    """GET /api/data should return validated study_data.json contents."""
    client, _ = isolated_client
    response = client.get("/api/data")
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["project_name"] == "Plano de Estudos"
    assert len(body["days"]) == 2
    assert body["days"][0]["tasks"][0]["id"] == "t-001"


def test_post_data_atomic_write_and_sorting(isolated_client: tuple[TestClient, Path]) -> None:
    """POST /api/data should sort days chronologically, update timestamp, and leave no temp files."""
    client, tmp_path = isolated_client
    unsorted_payload = {
        "meta": {
            "project_name": "Meu Estudo",
            "last_updated": "2020-01-01T00:00:00",
            "pomodoro_minutes": 30,
        },
        "days": [
            SAMPLE_DATA["days"][1],
            SAMPLE_DATA["days"][0],
        ],
    }

    response = client.post("/api/data", json=unsorted_payload)
    assert response.status_code == 200
    saved = response.json()
    assert [d["date"] for d in saved["days"]] == ["2026-11-26", "2026-11-27"]
    assert saved["meta"]["last_updated"] != "2020-01-01T00:00:00"
    assert saved["meta"]["pomodoro_minutes"] == 30

    # Verify disk contents and ensure no leftover temp files exist
    data_dir = tmp_path / "data"
    assert [p.name for p in data_dir.iterdir()] == ["study_data.json"]
    disk_data = json.loads((data_dir / "study_data.json").read_text(encoding="utf-8"))
    assert disk_data["meta"]["project_name"] == "Meu Estudo"


@pytest.mark.parametrize(
    "mutator",
    [
        # Invalid task status
        lambda d: d["days"][0]["tasks"][0].update({"status": "archived"}),
        # Negative time_spent_minutes
        lambda d: d["days"][0]["tasks"][0].update({"time_spent_minutes": -5}),
        # Duplicate task ID across days
        lambda d: d["days"][1]["tasks"][0].update({"id": "t-001"}),
        # Unexpected extra schema field
        lambda d: d["meta"].update({"unexpected_key": True}),
    ],
)
def test_post_data_rejects_invalid_payloads(
    isolated_client: tuple[TestClient, Path], mutator
) -> None:
    """POST /api/data should strictly reject schema violations with HTTP 422."""
    client, _ = isolated_client
    payload = json.loads(json.dumps(SAMPLE_DATA))
    mutator(payload)

    response = client.post("/api/data", json=payload)
    assert response.status_code == 422


def test_get_progress_md(isolated_client: tuple[TestClient, Path]) -> None:
    """GET /api/progress-md should return the current Markdown content."""
    client, _ = isolated_client
    response = client.get("/api/progress-md")
    assert response.status_code == 200
    assert "Progresso de Estudos" in response.text


def test_get_notebooklm_guide(isolated_client: tuple[TestClient, Path]) -> None:
    """GET /api/notebooklm-guide should return the AI tutor prompt guide."""
    client, _ = isolated_client
    response = client.get("/api/notebooklm-guide")
    assert response.status_code == 200
    assert "NotebookLM" in response.text


def test_post_data_persists_task_comments(isolated_client: tuple[TestClient, Path]) -> None:
    """POST /api/data should persist optional per-task comments cleanly."""
    client, _ = isolated_client
    payload = json.loads(json.dumps(SAMPLE_DATA))
    payload["days"][1]["tasks"][0]["comments"] = "Revisar exemplo prático da questão 3."

    response = client.post("/api/data", json=payload)
    assert response.status_code == 200
    saved = response.json()
    assert saved["days"][1]["tasks"][0]["comments"] == "Revisar exemplo prático da questão 3."


def test_references_get_and_post_syncs_markdown(isolated_client: tuple[TestClient, Path]) -> None:
    """GET/POST /api/references should persist references JSON and sync REFERENCIAS_E_METAS.md."""
    client, tmp_path = isolated_client

    initial = client.get("/api/references")
    assert initial.status_code == 200
    assert initial.json()["papers"] == []

    payload = {
        "papers": [{"id": "p-001", "title": "Artigo Base 2024", "status": "read", "optional": False}],
        "criteria": [{"id": "c-001", "title": "Explico os fundamentos", "done": True}],
        "book_title": "Livro de Referência",
        "book_chapters": [{"id": "b-001", "title": "Cap. 1", "done": False}],
        "doubts": "Qual abordagem escolher primeiro?",
        "decision_question": "Qual o objetivo principal deste ciclo?",
        "decision_families": "Abordagem A vs Abordagem B",
    }

    saved = client.post("/api/references", json=payload)
    assert saved.status_code == 200
    assert saved.json()["papers"][0]["status"] == "read"

    md_text = (tmp_path / "docs" / "REFERENCIAS_E_METAS.md").read_text(encoding="utf-8")
    assert "Artigo Base 2024" in md_text
    assert "`lido`" in md_text
    assert "- [x] Explico os fundamentos" in md_text
    assert "Abordagem A vs Abordagem B" in md_text


def test_generate_md_without_api_key_returns_400(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """POST /api/generate-md should return 400 instructing Antigravity usage when key is missing."""
    client, _ = isolated_client
    response = client.post("/api/generate-md")
    assert response.status_code == 400
    assert "Antigravity" in response.json()["detail"]


def test_generate_md_with_mocked_gemini_client(
    isolated_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /api/generate-md should write generated Markdown when GEMINI_API_KEY is configured."""
    client, tmp_path = isolated_client
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")

    fake_markdown = (
        "```markdown\n"
        "# Progresso de Estudos — Plano de Estudos\n"
        "*Última atualização: 2026-11-27*\n"
        "```"
    )

    class FakeInteractions:
        def create(self, **kwargs):
            assert kwargs["model"] == md_generator.DEFAULT_GEMINI_MODEL
            assert kwargs["store"] is False
            assert kwargs["timeout"] == md_generator.API_TIMEOUT_SECONDS
            assert kwargs["generation_config"]["thinking_level"] == "low"
            return SimpleNamespace(output_text=fake_markdown)

    class FakeClient:
        def __init__(self, api_key: str) -> None:
            assert api_key == "test-key-123"
            self.interactions = FakeInteractions()

    monkeypatch.setattr(md_generator, "_create_genai_client", lambda api_key: FakeClient(api_key))

    response = client.post("/api/generate-md")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["content"].startswith("# Progresso de Estudos")
    assert "```" not in body["content"]

    saved_md = (tmp_path / "docs" / "PROGRESSO_ESTUDOS.md").read_text(encoding="utf-8")
    assert saved_md == body["content"]


def test_desktop_pick_available_port() -> None:
    """pick_available_port should honor a free preferred port (including on Windows) and fall back when busy."""
    import socket

    free_port = desktop.pick_available_port("127.0.0.1", 0)
    assert isinstance(free_port, int)
    assert 1 <= free_port <= 65535

    # Regression: reusing a connect_ex() socket for bind() raises WSAEINVAL on Windows and skipped preferred_port
    assert desktop.pick_available_port("127.0.0.1", free_port) == free_port

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.bind(("127.0.0.1", free_port))
        occupied.listen(1)
        fallback = desktop.pick_available_port("127.0.0.1", free_port)
        assert fallback != free_port
        assert 1 <= fallback <= 65535


def test_multi_plan_lifecycle(isolated_client: tuple[TestClient, Path]) -> None:
    """Creating, switching, renaming, and deleting plans should isolate and preserve data."""
    client, _ = isolated_client

    initial = client.get("/api/plans")
    assert initial.status_code == 200
    assert len(initial.json()["plans"]) == 1
    first_id = initial.json()["active_plan_id"]

    # Create Plan 2 with interactive starter template
    created = client.post(
        "/api/plans",
        json={"name": "Inglês Avançado", "subtitle": "Foco em conversação", "starter_template": True},
    )
    assert created.status_code == 200
    plan2_id = created.json()["active_plan_id"]
    assert plan2_id != first_id
    assert len(created.json()["plans"]) == 2

    # Active data should now be Plan 2's starter tasks
    plan2_data = client.get("/api/data").json()
    assert plan2_data["meta"]["project_name"] == "Inglês Avançado"
    assert len(plan2_data["days"]) == 3

    # Switching back to Plan 1 restores original tasks intact
    switched = client.post("/api/plans/activate", json={"plan_id": first_id})
    assert switched.status_code == 200
    assert client.get("/api/data").json()["meta"]["project_name"] == "Plano de Estudos"

    # Rename Plan 2 and then delete it cleanly
    renamed = client.patch(f"/api/plans/{plan2_id}", json={"name": "Inglês C1"})
    assert renamed.status_code == 200
    assert any(p["name"] == "Inglês C1" for p in renamed.json()["plans"])

    deleted = client.delete(f"/api/plans/{plan2_id}")
    assert deleted.status_code == 200
    assert len(deleted.json()["plans"]) == 1


def test_api_key_settings_mask_and_clear(isolated_client: tuple[TestClient, Path]) -> None:
    """GET/POST /api/settings/api-key should save to .env, mask key, and allow clearing."""
    client, tmp_path = isolated_client

    status_before = client.get("/api/settings/api-key").json()
    assert status_before["configured"] is False

    saved = client.post(
        "/api/settings/api-key",
        json={"api_key": "test-dummy-secret-9876", "model": "gemini-3.5-flash-lite"},
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body["configured"] is True
    assert body["masked"] == "test••••9876"
    assert "dummy" not in body["masked"]
    assert "test-dummy-secret-9876" in (tmp_path / ".env").read_text(encoding="utf-8")

    cleared = client.post("/api/settings/api-key", json={"clear_key": True})
    assert cleared.status_code == 200
    assert cleared.json()["configured"] is False


def test_generate_ico_file_valid_header(tmp_path: Path) -> None:
    """Pure-Python ICO generator should output a valid Windows ICO binary."""
    from scripts.generate_icon import generate_ico_file

    ico_path = generate_ico_file(tmp_path / "folio.ico", sizes=(16, 32))
    raw = ico_path.read_bytes()
    assert raw[:6] == b"\x00\x00\x01\x00\x02\x00"
    assert len(raw) > 200


def test_data_version_changes_on_external_disk_edit(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """GET /api/data-version should change on external disk edits and include workspace_path."""
    client, tmp_path = isolated_client
    payload1 = client.get("/api/data-version").json()
    v1 = payload1["version"]
    assert payload1["workspace_path"] == str(main.BASE_DIR)

    data_file = tmp_path / "data" / "study_data.json"
    data_file.write_text(data_file.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    v2 = client.get("/api/data-version").json()["version"]
    assert v1 != v2


def test_open_project_folder_invokes_os_helper(
    isolated_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /api/open-project-folder should invoke the OS directory opener with BASE_DIR."""
    client, _ = isolated_client
    opened: list[Path] = []
    monkeypatch.setattr(main, "_open_directory_in_os", lambda path: opened.append(path))

    response = client.post("/api/open-project-folder")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert opened == [main.BASE_DIR]


def test_ui_preferences_persist_tutorial_dismissed(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """GET/POST /api/settings/ui should persist tutorial_dismissed and theme prefs on disk."""
    client, tmp_path = isolated_client

    initial = client.get("/api/settings/ui").json()
    assert initial["tutorial_dismissed"] is False

    saved = client.post(
        "/api/settings/ui",
        json={
            "palette": "botanico",
            "mode": "dark",
            "glass": "liquid",
            "motion": True,
            "tutorial_dismissed": True,
        },
    )
    assert saved.status_code == 200
    assert saved.json()["tutorial_dismissed"] is True
    assert (tmp_path / "data" / "ui_prefs.json").exists()

    reloaded = client.get("/api/settings/ui").json()
    assert reloaded["tutorial_dismissed"] is True
    assert reloaded["palette"] == "botanico"
    assert reloaded["preferred_agent"] == "antigravity"

    updated_agent = client.post(
        "/api/settings/ui",
        json={
            "palette": "botanico",
            "mode": "dark",
            "glass": "liquid",
            "motion": True,
            "tutorial_dismissed": True,
            "preferred_agent": "claude",
        },
    )
    assert updated_agent.status_code == 200
    assert updated_agent.json()["preferred_agent"] == "claude"
    assert client.get("/api/settings/ui").json()["preferred_agent"] == "claude"


def test_open_agent_handles_found_and_not_found(
    isolated_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /api/open-agent should launch a detected agent or return a friendly not_found payload."""
    client, _ = isolated_client

    monkeypatch.setattr(main, "_find_agent_command", lambda agent, ws: None)
    missing = client.post("/api/open-agent", json={"agent": "claude"})
    assert missing.status_code == 200
    body = missing.json()
    assert body["status"] == "not_found"
    assert body["agent"] == "claude"
    assert body["install_url"].startswith("https://")

    launched: list[list[str]] = []
    monkeypatch.setattr(
        main,
        "_find_agent_command",
        lambda agent, ws: ("Google Antigravity", ["antigravity", str(ws)], False),
    )
    monkeypatch.setattr(
        main,
        "_launch_agent_process",
        lambda argv, ws, needs_console: launched.append(argv),
    )
    opened = client.post("/api/open-antigravity")
    assert opened.status_code == 200
    assert opened.json()["status"] == "opened"
    assert len(launched) == 1
    assert launched[0][0] == "antigravity"


def test_multi_provider_api_key_isolation_and_generation(
    isolated_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Summary API should support switching between Gemini, Claude, and OpenAI without losing keys."""
    client, tmp_path = isolated_client

    # Configure Claude key and verify it isolates cleanly from Gemini
    saved_claude = client.post(
        "/api/settings/api-key",
        json={"provider": "claude", "api_key": "sk-ant-demo-key-4321", "model": "claude-haiku-4-5"},
    )
    assert saved_claude.status_code == 200
    body = saved_claude.json()
    assert body["provider"] == "claude"
    assert body["configured"] is True
    assert body["masked"] == "sk-a••••4321"
    assert body["providers_configured"]["claude"] is True
    assert body["providers_configured"]["gemini"] is False

    # Mock Anthropic HTTPS response and trigger /api/generate-md
    monkeypatch.setattr(
        md_generator,
        "_post_json_http",
        lambda url, headers, payload: {
            "content": [{"type": "text", "text": "# Progresso de Estudos — Claude\n"}]
        },
    )
    gen_claude = client.post("/api/generate-md")
    assert gen_claude.status_code == 200
    assert "Claude" in gen_claude.json()["content"]

    # Switch to OpenAI and verify Claude key stays configured in providers_configured
    saved_openai = client.post(
        "/api/settings/api-key",
        json={"provider": "openai", "api_key": "sk-proj-demo-key-7788", "model": "gpt-4.1-mini"},
    )
    assert saved_openai.status_code == 200
    assert saved_openai.json()["provider"] == "openai"
    assert saved_openai.json()["providers_configured"]["claude"] is True
    assert saved_openai.json()["providers_configured"]["openai"] is True

    monkeypatch.setattr(
        md_generator,
        "_post_json_http",
        lambda url, headers, payload: {"output_text": "# Progresso de Estudos — OpenAI\n"},
    )
    gen_openai = client.post("/api/generate-md")
    assert gen_openai.status_code == 200
    assert "OpenAI" in (tmp_path / "docs" / "PROGRESSO_ESTUDOS.md").read_text(encoding="utf-8")


def test_plan_name_syncs_bidirectionally(isolated_client: tuple[TestClient, Path]) -> None:
    """Renaming the active plan via PATCH /api/plans or POST /api/data should keep both in sync."""
    client, _ = isolated_client

    plans = client.get("/api/plans").json()
    active_id = plans["active_plan_id"]

    patched = client.patch(f"/api/plans/{active_id}", json={"name": "Biologia Molecular"})
    assert patched.status_code == 200
    assert client.get("/api/data").json()["meta"]["project_name"] == "Biologia Molecular"

    updated_data = client.get("/api/data").json()
    updated_data["meta"]["project_name"] = "Biologia Celular"
    assert client.post("/api/data", json=updated_data).status_code == 200
    assert client.get("/api/plans").json()["plans"][0]["name"] == "Biologia Celular"


def test_ai_safety_rule_files_exist() -> None:
    """Repository should ship auto-discovered AI operator safety rules protecting code and design."""
    repo_root = Path(__file__).resolve().parent.parent
    for rel in ("AGENT_RULES.md", "AGENTS.md", "CLAUDE.md", ".agents/rules/folio-operator.md"):
        content = (repo_root / rel).read_text(encoding="utf-8")
        assert "AGENT_RULES.md" in content or "Fronteira de Segurança" in content


def test_external_active_plan_switch_does_not_overwrite_other_plan(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Explicit ?plan_id saves must never contaminate another plan even after external active_plan_id switch."""
    client, tmp_path = isolated_client

    # Bootstrap plan-001 ("Física") and create plan-002 ("Inglês", now active)
    p1 = client.get("/api/plans").json()
    p1_id = p1["active_plan_id"]
    client.patch(f"/api/plans/{p1_id}", json={"name": "Física"})

    p2 = client.post("/api/plans", json={"name": "Inglês", "starter_template": False}).json()
    p2_id = p2["active_plan_id"]
    assert p2_id != p1_id
    assert p2_id == "plan-002"

    # Simulate Scenario 2/3: active_plan_id is plan-002, but UI tab still edits plan-001 via ?plan_id=plan-001
    p1_data = client.get(f"/api/data?plan_id={p1_id}").json()
    p1_data["meta"]["project_name"] = "Física Quântica"
    p1_data["days"][0]["tasks"].append(
        {
            "id": "t-099",
            "title": "Equação de Schrödinger",
            "description": "Isolada no plano 1",
            "status": "pending",
            "time_spent_minutes": 0,
        }
    )
    saved_p1 = client.post(f"/api/data?plan_id={p1_id}", json=p1_data)
    assert saved_p1.status_code == 200

    saved_refs = client.post(
        f"/api/references?plan_id={p1_id}",
        json={"papers": [{"id": "p-001", "title": "Paper Física", "status": "reading", "optional": False}]},
    )
    assert saved_refs.status_code == 200

    # plan-001 must have the updates (including plan name in plans.json), while plan-002 stays untouched
    assert client.get(f"/api/data?plan_id={p1_id}").json()["meta"]["project_name"] == "Física Quântica"
    p2_data = client.get(f"/api/data?plan_id={p2_id}").json()
    assert p2_data["meta"]["project_name"] == "Inglês"
    assert all(t["id"] != "t-099" for d in p2_data["days"] for t in d["tasks"])
    assert client.get(f"/api/references?plan_id={p2_id}").json()["papers"] == []

    plans_after = client.get("/api/plans").json()
    assert plans_after["active_plan_id"] == p2_id
    assert next(p for p in plans_after["plans"] if p["id"] == p1_id)["name"] == "Física Quântica"
    assert next(p for p in plans_after["plans"] if p["id"] == p2_id)["name"] == "Inglês"

    # No editable root mirrors remain
    assert not (tmp_path / "data" / "study_data.json").exists()
    assert not (tmp_path / "data" / "references_data.json").exists()
    assert not (tmp_path / "docs" / "PROGRESSO_ESTUDOS.md").exists()
    assert not (tmp_path / "docs" / "REFERENCIAS_E_METAS.md").exists()


def test_direct_plan_folder_edit_survives_plan_switch(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Direct edits to data/plans/plan-001/study_data.json must survive switching plans and trigger data-version."""
    client, tmp_path = isolated_client

    p1_id = client.get("/api/plans").json()["active_plan_id"]
    p2_id = client.post("/api/plans", json={"name": "Plano B", "starter_template": False}).json()[
        "active_plan_id"
    ]
    client.post("/api/plans/activate", json={"plan_id": p1_id})
    v_before = client.get("/api/data-version").json()["version"]

    # Simulate an AI agent editing data/plans/plan-001/study_data.json directly on disk
    p1_file = tmp_path / "data" / "plans" / p1_id / "study_data.json"
    disk_json = json.loads(p1_file.read_text(encoding="utf-8"))
    disk_json["days"][0]["comments"] = "Edição direta do agente no plano 1"
    p1_file.write_text(json.dumps(disk_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    v_after = client.get("/api/data-version").json()["version"]
    assert v_after != v_before

    # Switch to Plan B and back to Plan 1 — direct edit must remain 100% preserved
    assert client.post("/api/plans/activate", json={"plan_id": p2_id}).status_code == 200
    assert client.post("/api/plans/activate", json={"plan_id": p1_id}).status_code == 200
    reloaded = client.get(f"/api/data?plan_id={p1_id}").json()
    assert reloaded["days"][0]["comments"] == "Edição direta do agente no plano 1"


def test_rolling_backups_created_on_save(isolated_client: tuple[TestClient, Path]) -> None:
    """Saves in multi-plan mode must keep at most 5 rolling backups per filename in data/.backups/<plan_id>/."""
    client, tmp_path = isolated_client
    plan_id = client.get("/api/plans").json()["active_plan_id"]
    study_payload = client.get(f"/api/data?plan_id={plan_id}").json()

    for idx in range(7):
        study_payload["days"][0]["comments"] = f"Revisão {idx}"
        assert client.post(f"/api/data?plan_id={plan_id}", json=study_payload).status_code == 200
        assert (
            client.post(
                f"/api/references?plan_id={plan_id}",
                json={"doubts": f"Dúvida {idx}"},
            ).status_code
            == 200
        )

    backup_dir = tmp_path / "data" / ".backups" / plan_id
    study_backups = sorted(backup_dir.glob("*_study_data.json"))
    refs_backups = sorted(backup_dir.glob("*_references_data.json"))
    assert len(study_backups) == 5
    # First references POST happened when references_data.json didn't exist yet (6 overwrites -> capped at 5)
    assert len(refs_backups) == 5


def test_legacy_root_migration_moves_files_safely(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Legacy root files should sync when newer & matching project_name, and never overwrite mismatched plans."""
    client, tmp_path = isolated_client

    # Part (a): Bootstrap plans.json first, then place a newer matching root file and verify sync + archive
    p1_id = client.get("/api/plans").json()["active_plan_id"]
    plan_folder = tmp_path / "data" / "plans" / p1_id
    root_study = tmp_path / "data" / "study_data.json"
    root_refs = tmp_path / "data" / "references_data.json"
    root_prog = tmp_path / "docs" / "PROGRESSO_ESTUDOS.md"
    root_refs_md = tmp_path / "docs" / "REFERENCIAS_E_METAS.md"

    time.sleep(0.01)
    matching_payload = json.loads(json.dumps(SAMPLE_DATA))
    matching_payload["days"][0]["comments"] = "Migrado com segurança da raiz"
    root_study.write_text(json.dumps(matching_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    root_refs.write_text(json.dumps({"doubts": "Dúvida raiz"}), encoding="utf-8")
    root_prog.write_text("# Progresso Raiz\n", encoding="utf-8")
    root_refs_md.write_text("# Refs Raiz\n", encoding="utf-8")

    loaded = client.get(f"/api/data?plan_id={p1_id}").json()
    assert loaded["days"][0]["comments"] == "Migrado com segurança da raiz"
    assert not root_study.exists()
    assert not root_refs.exists()
    assert not root_prog.exists()
    assert not root_refs_md.exists()

    migration_root = tmp_path / "data" / ".backups" / "legacy-root-migration"
    batches = list(migration_root.iterdir())
    assert len(batches) >= 1
    assert any((b / "study_data.json").exists() for b in batches)

    # Part (b): Mismatched project_name in stale root file must NOT overwrite active plan
    p2_id = client.post("/api/plans", json={"name": "Inglês", "starter_template": False}).json()[
        "active_plan_id"
    ]
    mismatched_payload = json.loads(json.dumps(SAMPLE_DATA))
    mismatched_payload["meta"]["project_name"] = "Física Antiga"
    mismatched_payload["days"][0]["comments"] = "NÃO DEVE SOBRESCREVER INGLÊS"
    root_study.write_text(json.dumps(mismatched_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    p2_after = client.get(f"/api/data?plan_id={p2_id}").json()
    assert p2_after["meta"]["project_name"] == "Inglês"
    assert p2_after["days"][0]["comments"] != "NÃO DEVE SOBRESCREVER INGLÊS"
    assert not root_study.exists()
    assert (plan_folder / "study_data.json").exists()


def test_invalid_plan_id_returns_404(isolated_client: tuple[TestClient, Path]) -> None:
    """Unknown or invalid/path-traversal plan_id values must return HTTP 404 across all plan endpoints."""
    client, _ = isolated_client
    client.get("/api/plans")

    for bad_id in ("plan-999", "../secret", "bad.id"):
        assert client.get(f"/api/data?plan_id={bad_id}").status_code == 404
        assert client.post(f"/api/data?plan_id={bad_id}", json=SAMPLE_DATA).status_code == 404
        assert client.get(f"/api/references?plan_id={bad_id}").status_code == 404
        assert client.post(f"/api/references?plan_id={bad_id}", json={}).status_code == 404
        assert client.get(f"/api/progress-md?plan_id={bad_id}").status_code == 404
        assert client.post(f"/api/generate-md?plan_id={bad_id}").status_code == 404
        assert client.post("/api/plans/activate", json={"plan_id": bad_id}).status_code == 404
        if "/" not in bad_id:
            assert client.patch(f"/api/plans/{bad_id}", json={"name": "X"}).status_code == 404
            assert client.delete(f"/api/plans/{bad_id}").status_code == 404


def test_delete_plan_creates_backup_before_removing_folder(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Deleting a plan must archive its files into data/.backups/<plan_id>/ before removing the folder."""
    client, tmp_path = isolated_client
    client.get("/api/plans")
    p2_id = client.post("/api/plans", json={"name": "Temporário", "starter_template": True}).json()[
        "active_plan_id"
    ]
    assert (tmp_path / "data" / "plans" / p2_id / "study_data.json").exists()

    deleted = client.delete(f"/api/plans/{p2_id}")
    assert deleted.status_code == 200
    assert not (tmp_path / "data" / "plans" / p2_id).exists()

    backup_dir = tmp_path / "data" / ".backups" / p2_id
    assert any(backup_dir.glob("*_study_data.json"))


def test_within_day_task_order_persists_across_saves(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Reordering tasks within the same day must be preserved identically across POST and GET /api/data."""
    client, _ = isolated_client
    plan_id = client.get("/api/plans").json()["active_plan_id"]

    payload = {
        "meta": {
            "project_name": "Ordenação",
            "last_updated": "2026-11-27T10:00:00",
            "pomodoro_minutes": 25,
        },
        "days": [
            {
                "date": "2026-11-27",
                "hidden": False,
                "comments": "",
                "tasks": [
                    {"id": "t-001", "title": "Primeira", "description": "", "status": "pending", "time_spent_minutes": 0},
                    {"id": "t-002", "title": "Segunda", "description": "", "status": "pending", "time_spent_minutes": 0},
                    {"id": "t-003", "title": "Terceira", "description": "", "status": "pending", "time_spent_minutes": 0},
                ],
            }
        ],
    }
    assert client.post(f"/api/data?plan_id={plan_id}", json=payload).status_code == 200

    # Reorder tasks inside the same day: [t-003, t-001, t-002]
    tasks = payload["days"][0]["tasks"]
    payload["days"][0]["tasks"] = [tasks[2], tasks[0], tasks[1]]
    assert client.post(f"/api/data?plan_id={plan_id}", json=payload).status_code == 200

    reloaded = client.get(f"/api/data?plan_id={plan_id}").json()
    assert [t["id"] for t in reloaded["days"][0]["tasks"]] == ["t-003", "t-001", "t-002"]


def test_pomodoro_minutes_setting_persists_and_validates(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """pomodoro_minutes should isolate per plan, validate bounds [1..180], and frontend must support +MM:SS overtime."""
    client, _ = isolated_client
    p1_id = client.get("/api/plans").json()["active_plan_id"]
    p2_id = client.post("/api/plans", json={"name": "Plano 2", "starter_template": False}).json()[
        "active_plan_id"
    ]

    p1_data = client.get(f"/api/data?plan_id={p1_id}").json()
    p1_data["meta"]["pomodoro_minutes"] = 45
    assert client.post(f"/api/data?plan_id={p1_id}", json=p1_data).status_code == 200

    assert client.get(f"/api/data?plan_id={p1_id}").json()["meta"]["pomodoro_minutes"] == 45
    assert client.get(f"/api/data?plan_id={p2_id}").json()["meta"]["pomodoro_minutes"] == 25

    for invalid_minutes in (0, 181):
        bad = json.loads(json.dumps(p1_data))
        bad["meta"]["pomodoro_minutes"] = invalid_minutes
        assert client.post(f"/api/data?plan_id={p1_id}", json=bad).status_code == 422

    repo_root = Path(__file__).resolve().parent.parent
    app_js = (repo_root / "static" / "app.js").read_text(encoding="utf-8")
    assert "TEMPO EXTRA" in app_js
    assert "+${String(mins)" in app_js


def test_multi_ia_settings_and_preferred_agent(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Settings should persist all 4 preferred_agent providers, validate invalid ones, and isolate API keys."""
    client, _ = isolated_client

    for agent in ("antigravity", "claude", "cursor", "codex"):
        res = client.post("/api/settings/ui", json={"preferred_agent": agent})
        assert res.status_code == 200
        assert res.json()["preferred_agent"] == agent
        assert client.get("/api/settings/ui").json()["preferred_agent"] == agent

    assert client.post("/api/settings/ui", json={"preferred_agent": "unknown_ai"}).status_code == 422

    # Save Gemini & OpenAI keys, clear Gemini, confirm OpenAI remains configured
    assert (
        client.post(
            "/api/settings/api-key",
            json={"provider": "gemini", "api_key": "gem-test-key-1234", "model": "gemini-3.5-flash-lite"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/settings/api-key",
            json={"provider": "openai", "api_key": "sk-proj-test-5678", "model": "gpt-4.1-mini"},
        ).status_code
        == 200
    )
    cleared = client.post("/api/settings/api-key", json={"provider": "gemini", "clear_key": True})
    assert cleared.status_code == 200
    assert cleared.json()["providers_configured"]["gemini"] is False
    assert cleared.json()["providers_configured"]["openai"] is True


def test_bootstrap_frozen_workspace_seeds_multi_plan_and_upgrades_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Frozen first-run must seed plans.json + plan-001 directly, and upgrades must refresh outdated rules only."""
    bundle_dir = tmp_path / "bundle"
    bundle_dir.mkdir()
    (bundle_dir / ".agents" / "rules").mkdir(parents=True)
    (bundle_dir / "docs").mkdir(parents=True)

    (bundle_dir / "AGENT_RULES.md").write_text("# Regras\nRegra Anti-Mistura e Plano-alvo em data/plans/<plan_id>/\n", encoding="utf-8")
    (bundle_dir / "AGENTS.md").write_text("# AGENTS\nRegra Anti-Mistura e Plano-alvo\n", encoding="utf-8")
    (bundle_dir / "CLAUDE.md").write_text("# CLAUDE\nRegra Anti-Mistura e Plano-alvo\n", encoding="utf-8")
    (bundle_dir / ".agents" / "rules" / "folio-operator.md").write_text("# Op\nAnti-Mistura <plan_id>\n", encoding="utf-8")
    (bundle_dir / "docs" / "GUIA_NOTEBOOKLM.md").write_text("# Guia\n**Plano-alvo:** Nome\n", encoding="utf-8")
    (bundle_dir / "docs" / "TUTORIAL.md").write_text("# Tutorial\nReordenar no mesmo dia com ↑ / ↓\n", encoding="utf-8")

    # (a) Fresh workspace seeding
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(main, "BUNDLE_DIR", bundle_dir)
    monkeypatch.setattr(main, "BASE_DIR", fresh)
    monkeypatch.setattr(main, "DATA_FILE", fresh / "data" / "study_data.json")
    monkeypatch.setattr(main, "REFERENCES_FILE", fresh / "data" / "references_data.json")
    monkeypatch.setattr(main, "PLANS_INDEX_FILE", fresh / "data" / "plans.json")
    monkeypatch.setattr(main, "PLANS_DIR", fresh / "data" / "plans")
    monkeypatch.setattr(main, "PROGRESS_MD_FILE", fresh / "docs" / "PROGRESSO_ESTUDOS.md")
    monkeypatch.setattr(main, "REFERENCES_MD_FILE", fresh / "docs" / "REFERENCIAS_E_METAS.md")

    main.bootstrap_frozen_workspace()

    assert (fresh / "data" / "plans.json").exists()
    assert (fresh / "data" / "plans" / "plan-001" / "study_data.json").exists()
    assert (fresh / "data" / "plans" / "plan-001" / "references_data.json").exists()
    assert (fresh / "data" / "plans" / "plan-001" / "PROGRESSO_ESTUDOS.md").exists()
    assert (fresh / "data" / "plans" / "plan-001" / "REFERENCIAS_E_METAS.md").exists()
    assert not (fresh / "data" / "study_data.json").exists()
    assert not (fresh / "docs" / "PROGRESSO_ESTUDOS.md").exists()
    assert (fresh / "AGENT_RULES.md").exists()

    # (b) Upgrade outdated rules without overwriting user data or CHANGELOG_IA.md
    upgrade = tmp_path / "upgrade"
    (upgrade / "data").mkdir(parents=True)
    (upgrade / "docs").mkdir(parents=True)
    (upgrade / "AGENT_RULES.md").write_text("# Legacy rules without markers\n", encoding="utf-8")
    (upgrade / "data" / "study_data.json").write_text('{"custom": true}\n', encoding="utf-8")
    (upgrade / "docs" / "CHANGELOG_IA.md").write_text("# Custom user changelog\n", encoding="utf-8")

    monkeypatch.setattr(main, "BASE_DIR", upgrade)
    monkeypatch.setattr(main, "DATA_FILE", upgrade / "data" / "study_data.json")
    monkeypatch.setattr(main, "REFERENCES_FILE", upgrade / "data" / "references_data.json")
    monkeypatch.setattr(main, "PLANS_INDEX_FILE", upgrade / "data" / "plans.json")
    monkeypatch.setattr(main, "PLANS_DIR", upgrade / "data" / "plans")
    monkeypatch.setattr(main, "PROGRESS_MD_FILE", upgrade / "docs" / "PROGRESSO_ESTUDOS.md")
    monkeypatch.setattr(main, "REFERENCES_MD_FILE", upgrade / "docs" / "REFERENCIAS_E_METAS.md")

    main.bootstrap_frozen_workspace()

    assert "Anti-Mistura" in (upgrade / "AGENT_RULES.md").read_text(encoding="utf-8")
    assert (upgrade / "data" / "study_data.json").read_text(encoding="utf-8") == '{"custom": true}\n'
    assert (upgrade / "docs" / "CHANGELOG_IA.md").read_text(encoding="utf-8") == "# Custom user changelog\n"


def test_desktop_portable_detection_accepts_plans_json(tmp_path: Path) -> None:
    """Portable mode must detect both data/plans.json and legacy data/study_data.json next to Folio.exe."""
    multi_dir = tmp_path / "multi"
    (multi_dir / "data").mkdir(parents=True)
    (multi_dir / "data" / "plans.json").write_text("{}", encoding="utf-8")
    assert desktop._prompt_frozen_workspace_dir(multi_dir) == multi_dir

    legacy_dir = tmp_path / "legacy"
    (legacy_dir / "data").mkdir(parents=True)
    (legacy_dir / "data" / "study_data.json").write_text("{}", encoding="utf-8")
    assert desktop._prompt_frozen_workspace_dir(legacy_dir) == legacy_dir


def test_windows_agent_launcher_quoting_and_detached_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windows CLI launcher must pass standalone binary arg to cmd.exe /k call and detach cleanly."""
    ws = tmp_path / "My Folio Workspace"
    ws.mkdir()
    binary = r"C:\Program Files\Claude\claude.exe"

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setattr(shutil, "which", lambda cmd: None)
    monkeypatch.setattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010, raising=False)
    monkeypatch.setattr(subprocess, "DETACHED_PROCESS", 0x00000008, raising=False)
    monkeypatch.setattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200, raising=False)

    argv, needs_console = main._build_cli_terminal_command(binary, ws)
    assert argv == ["cmd.exe", "/k", "call", binary]
    assert needs_console is True

    captured: list[tuple[list[str], dict[str, object]]] = []
    monkeypatch.setattr(
        subprocess,
        "Popen",
        lambda cmd_argv, **kw: captured.append((cmd_argv, kw)),
    )

    main._launch_agent_process(argv, ws, needs_console=True)
    main._launch_agent_process(["antigravity", str(ws)], ws, needs_console=False)

    assert len(captured) == 2
    console_kw = captured[0][1]
    assert console_kw["close_fds"] is True
    assert console_kw["cwd"] == str(ws.resolve())
    assert console_kw["creationflags"] == (0x00000010 | 0x00000200)

    gui_kw = captured[1][1]
    assert gui_kw["close_fds"] is True
    assert gui_kw["creationflags"] == (0x00000008 | 0x00000200)
    assert gui_kw["stdin"] is subprocess.DEVNULL
    assert gui_kw["stdout"] is subprocess.DEVNULL
    assert gui_kw["stderr"] is subprocess.DEVNULL


def test_snapshot_backup_same_microsecond_ordering(
    isolated_client: tuple[TestClient, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Backups taken within the exact same microsecond must keep the newest ones monotonically."""
    from datetime import datetime as real_datetime

    client, tmp_path = isolated_client
    plan_id = client.get("/api/plans").json()["active_plan_id"]
    src = tmp_path / "data" / "plans" / plan_id / "study_data.json"

    fixed_dt = real_datetime(2026, 11, 30, 15, 0, 0, 123456)
    monkeypatch.setattr(main, "datetime", SimpleNamespace(now=lambda: fixed_dt))

    for version in ("v1", "v2", "v3", "v4"):
        src.write_text(f'{{"version": "{version}"}}\n', encoding="utf-8")
        main._snapshot_backup(plan_id, "study_data.json", src, keep=2)

    backup_dir = tmp_path / "data" / ".backups" / plan_id
    backups = sorted(backup_dir.glob("*_study_data.json"), key=lambda p: p.name)
    assert [p.name for p in backups] == [
        "20261130_150000_123456_0002_study_data.json",
        "20261130_150000_123456_0003_study_data.json",
    ]
    assert [json.loads(p.read_text(encoding="utf-8"))["version"] for p in backups] == ["v3", "v4"]
    assert not (backup_dir / "20261130_150000_123456_0000_study_data.json").exists()
    assert not (backup_dir / "20261130_150000_123456_0001_study_data.json").exists()

    # Legacy unsequenced snapshot of the same timestamp must sort before sequenced backups and evict first
    legacy_path = backup_dir / "20261130_150000_123456_study_data.json"
    legacy_path.write_text('{"version": "legacy"}\n', encoding="utf-8")
    src.write_text('{"version": "v5"}\n', encoding="utf-8")
    main._snapshot_backup(plan_id, "study_data.json", src, keep=2)

    backups_after = sorted(backup_dir.glob("*_study_data.json"), key=lambda p: p.name)
    assert not legacy_path.exists()
    assert [p.name for p in backups_after] == [
        "20261130_150000_123456_0003_study_data.json",
        "20261130_150000_123456_0004_study_data.json",
    ]
    assert [json.loads(p.read_text(encoding="utf-8"))["version"] for p in backups_after] == ["v4", "v5"]


def test_legacy_root_migration_without_study_data_does_not_overwrite_existing(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """Orphaned root files without root study_data.json must not overwrite existing active-plan files."""
    client, tmp_path = isolated_client
    p1_id = client.get("/api/plans").json()["active_plan_id"]
    plan_folder = tmp_path / "data" / "plans" / p1_id

    assert (
        client.post(
            f"/api/references?plan_id={p1_id}",
            json={"doubts": "Atual do plano"},
        ).status_code
        == 200
    )
    active_prog = plan_folder / "PROGRESSO_ESTUDOS.md"
    active_prog.write_text("# Progresso Atual\n", encoding="utf-8")
    active_refs_md = plan_folder / "REFERENCIAS_E_METAS.md"
    active_refs_md.unlink(missing_ok=True)

    # Ensure root study_data.json is absent while orphaned newer files sit in root
    assert not (tmp_path / "data" / "study_data.json").exists()
    time.sleep(0.01)
    root_refs = tmp_path / "data" / "references_data.json"
    root_prog = tmp_path / "docs" / "PROGRESSO_ESTUDOS.md"
    root_refs_md = tmp_path / "docs" / "REFERENCIAS_E_METAS.md"
    root_refs.write_text(json.dumps({"doubts": "Órfão antigo"}), encoding="utf-8")
    root_prog.write_text("# Progresso Órfão\n", encoding="utf-8")
    root_refs_md.write_text("# Refs Órfã\n", encoding="utf-8")

    # Trigger migration via endpoint
    refs_loaded = client.get(f"/api/references?plan_id={p1_id}").json()
    assert refs_loaded["doubts"] == "Atual do plano"
    assert active_prog.read_text(encoding="utf-8") == "# Progresso Atual\n"
    assert active_refs_md.read_text(encoding="utf-8") == "# Refs Órfã\n"

    # All orphaned root files must be moved safely to legacy-root-migration
    assert not root_refs.exists()
    assert not root_prog.exists()
    assert not root_refs_md.exists()
    batches = list((tmp_path / "data" / ".backups" / "legacy-root-migration").iterdir())
    assert any((b / "references_data.json").exists() for b in batches)


def test_undo_redo_controls_present_and_snapshot_restore_works(
    isolated_client: tuple[TestClient, Path],
) -> None:
    """UI should expose Undo/Redo controls and backend should restore full plan snapshots cleanly."""
    client, _ = isolated_client

    html = client.get("/").text
    assert 'id="btn-undo"' in html
    assert 'id="btn-redo"' in html

    plans = client.get("/api/plans").json()
    plan_id = plans["active_plan_id"]
    before_study = client.get(f"/api/data?plan_id={plan_id}").json()
    before_refs = client.get(f"/api/references?plan_id={plan_id}").json()

    # Mutate both tasks (delete + edit) and references
    mutated_study = json.loads(json.dumps(before_study))
    mutated_study["days"][0]["tasks"] = []
    mutated_study["days"][1]["tasks"][0]["description"] = "Descrição alterada"
    assert client.post(f"/api/data?plan_id={plan_id}", json=mutated_study).status_code == 200

    mutated_refs = json.loads(json.dumps(before_refs))
    mutated_refs["doubts"] = "Dúvida temporária"
    assert client.post(f"/api/references?plan_id={plan_id}", json=mutated_refs).status_code == 200

    # Simulate Undo restoring exact prior snapshot for the same explicit plan_id
    assert client.post(f"/api/data?plan_id={plan_id}", json=before_study).status_code == 200
    assert client.post(f"/api/references?plan_id={plan_id}", json=before_refs).status_code == 200

    restored_study = client.get(f"/api/data?plan_id={plan_id}").json()
    restored_refs = client.get(f"/api/references?plan_id={plan_id}").json()
    assert len(restored_study["days"][0]["tasks"]) == 1
    assert restored_study["days"][0]["tasks"][0]["id"] == "t-001"
    assert restored_study["days"][1]["tasks"][0]["description"] == ""
    assert restored_refs["doubts"] == before_refs["doubts"]



