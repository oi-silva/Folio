"""Automated API and persistence tests for the AI-Guided Study Tracker."""

from __future__ import annotations

import json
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
    """pick_available_port should return a valid local TCP port number."""
    port = desktop.pick_available_port("127.0.0.1", 0)
    assert isinstance(port, int)
    assert 1 <= port <= 65535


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
