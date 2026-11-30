"""Optional multi-provider AI integration (Gemini, Claude, OpenAI) to regenerate docs/PROGRESSO_ESTUDOS.md."""

from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

from app.models import StudyData

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
PLACEHOLDER_API_KEY = "your_gemini_api_key_here"
API_TIMEOUT_SECONDS = 25.0

PROVIDER_ENV_KEYS: dict[str, str] = {
    "gemini": "GEMINI_API_KEY",
    "claude": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}
PROVIDER_MODEL_ENV_KEYS: dict[str, str] = {
    "gemini": "GEMINI_MODEL",
    "claude": "ANTHROPIC_MODEL",
    "openai": "OPENAI_MODEL",
}
PROVIDER_DEFAULT_MODELS: dict[str, str] = {
    "gemini": DEFAULT_GEMINI_MODEL,
    "claude": "claude-haiku-4-5",
    "openai": "gpt-4.1-mini",
}
PLACEHOLDER_KEYS: set[str] = {
    PLACEHOLDER_API_KEY,
    "your_anthropic_api_key_here",
    "your_openai_api_key_here",
}

# Use uvicorn's error logger so diagnostic lines always appear in the server console
logger = logging.getLogger("uvicorn.error")


class MissingApiKeyError(RuntimeError):
    """Raised when the selected provider API key is missing or still set to a placeholder."""


class MarkdownGenerationError(RuntimeError):
    """Raised when the AI provider API call fails or returns empty content."""


def compute_study_metrics(study_data: StudyData) -> dict[str, Any]:
    """Deterministically compute summary metrics from study_data.json."""
    total_tasks = 0
    completed_tasks = 0
    total_minutes = 0
    active_days = 0

    for day in study_data.days:
        if not day.hidden:
            active_days += 1
        for task in day.tasks:
            total_tasks += 1
            total_minutes += task.time_spent_minutes
            if task.status == "done":
                completed_tasks += 1

    completion_pct = round((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
    hours, minutes = divmod(total_minutes, 60)

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_pct": completion_pct,
        "total_minutes": total_minutes,
        "formatted_time": f"{hours}h {minutes}m",
        "active_days": active_days,
    }


def strip_markdown_fences(raw_text: str) -> str:
    """Remove outer triple-backtick fences if the model wrapped the Markdown document."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:markdown|md)?\s*\n(.*?)\n```$", cleaned, flags=re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip() + "\n"
    return cleaned + "\n"


def resolve_provider_config(
    env_path: Path | None = None,
    provider_override: str | None = None,
) -> tuple[str, str, str]:
    """Resolve (provider, api_key, model_name) from process env falling back to .env."""
    dotenv_map = dotenv_values(env_path) if (env_path is not None and env_path.exists()) else {}

    raw_provider = (
        provider_override
        or os.getenv("AI_SUMMARY_PROVIDER")
        or dotenv_map.get("AI_SUMMARY_PROVIDER")
        or "gemini"
    ).strip().lower()
    provider = raw_provider if raw_provider in PROVIDER_ENV_KEYS else "gemini"

    key_var = PROVIDER_ENV_KEYS[provider]
    model_var = PROVIDER_MODEL_ENV_KEYS[provider]
    default_model = PROVIDER_DEFAULT_MODELS[provider]

    api_key = (os.getenv(key_var) or dotenv_map.get(key_var) or "").strip()
    if api_key in PLACEHOLDER_KEYS:
        api_key = ""

    model_name = (
        os.getenv(model_var) or dotenv_map.get(model_var) or default_model
    ).strip() or default_model
    return provider, api_key, model_name


def _create_genai_client(api_key: str) -> Any:
    """Create a Google GenAI client lazily with fail-fast timeout and no hidden retry loops."""
    from google import genai

    return genai.Client(
        api_key=api_key,
        http_options={
            "timeout": int(API_TIMEOUT_SECONDS * 1000),
            "retry_options": {"attempts": 1},
        },
    )


def _post_json_http(url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    """Send an HTTPS JSON POST request using Python stdlib (zero extra dependencies)."""
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT_SECONDS) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"HTTP {exc.code}: {detail[:240]}") from exc


def _call_gemini_api(
    api_key: str,
    model_name: str,
    system_instruction: str,
    user_prompt: str,
) -> str:
    """Call Google Gemini via the official google-genai Interactions API."""
    client = _create_genai_client(api_key=api_key)
    interaction = client.interactions.create(
        model=model_name,
        system_instruction=system_instruction,
        input=user_prompt,
        store=False,
        timeout=API_TIMEOUT_SECONDS,
        generation_config={
            "thinking_level": "low",
            "max_output_tokens": 2048,
        },
    )
    return str(interaction.output_text or "")


def _call_claude_api(
    api_key: str,
    model_name: str,
    system_instruction: str,
    user_prompt: str,
) -> str:
    """Call Anthropic Claude Messages API via stdlib HTTPS."""
    data = _post_json_http(
        url="https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        payload={
            "model": model_name,
            "max_tokens": 2048,
            "system": system_instruction,
            "messages": [{"role": "user", "content": user_prompt}],
        },
    )
    blocks = data.get("content") or []
    parts = [str(block.get("text", "")) for block in blocks if block.get("type") == "text"]
    return "\n".join(part for part in parts if part).strip()


def _call_openai_api(
    api_key: str,
    model_name: str,
    system_instruction: str,
    user_prompt: str,
) -> str:
    """Call OpenAI Responses API via stdlib HTTPS."""
    data = _post_json_http(
        url="https://api.openai.com/v1/responses",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        payload={
            "model": model_name,
            "instructions": system_instruction,
            "input": user_prompt,
            "max_output_tokens": 2048,
            "store": False,
        },
    )
    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return data["output_text"]

    parts: list[str] = []
    for item in data.get("output") or []:
        for content in item.get("content") or []:
            text = content.get("text")
            if isinstance(text, str) and text:
                parts.append(text)
    return "\n".join(parts).strip()


def generate_progress_markdown(
    study_data: StudyData,
    agent_rules_path: Path,
    env_path: Path | None = None,
) -> str:
    """Generate an updated PROGRESSO_ESTUDOS.md using the configured AI summary provider."""
    provider, api_key, model_name = resolve_provider_config(env_path=env_path)
    if not api_key:
        key_var = PROVIDER_ENV_KEYS[provider]
        raise MissingApiKeyError(
            f"Chave {key_var} não configurada em Configurações (⚙). "
            "Configure sua chave opcional ou utilize o fluxo via Antigravity / agente local."
        )

    agent_rules_text = (
        agent_rules_path.read_text(encoding="utf-8") if agent_rules_path.exists() else ""
    )
    metrics = compute_study_metrics(study_data)
    today_iso = datetime.now().strftime("%Y-%m-%d")

    system_instruction = (
        "Você é o Operador do Plano de Estudos do Folio. "
        "Gere exclusivamente o conteúdo final em Markdown de docs/PROGRESSO_ESTUDOS.md "
        "seguindo rigorosamente a Seção 5 de AGENT_RULES.md. "
        "Não adicione comentários extras antes ou depois do documento, nem blocos de código envolvendo o resultado. "
        "Use exatamente os números pré-calculados fornecidos no prompt."
    )

    user_prompt = (
        f"Data atual para o cabeçalho (*Última atualização*): {today_iso}\n\n"
        f"## Métricas pré-calculadas (use estes valores exatos)\n"
        f"{json.dumps(metrics, ensure_ascii=False, indent=2)}\n\n"
        f"## Regras (AGENT_RULES.md)\n"
        f"{agent_rules_text}\n\n"
        f"## Dados atuais (data/study_data.json)\n"
        f"{json.dumps(study_data.model_dump(), ensure_ascii=False, indent=2)}\n"
    )

    started_at = time.monotonic()
    logger.info(
        "Generating PROGRESSO_ESTUDOS.md via %s API (model=%s)...",
        provider,
        model_name,
    )

    try:
        if provider == "claude":
            output_text = _call_claude_api(api_key, model_name, system_instruction, user_prompt)
        elif provider == "openai":
            output_text = _call_openai_api(api_key, model_name, system_instruction, user_prompt)
        else:
            output_text = _call_gemini_api(api_key, model_name, system_instruction, user_prompt)
    except Exception as exc:  # pragma: no cover - defensive wrapper for SDK/network errors
        elapsed = time.monotonic() - started_at
        logger.error(
            "%s API call failed after %.2fs (model=%s): %s",
            provider,
            elapsed,
            model_name,
            exc,
        )
        raise MarkdownGenerationError(f"Falha ao chamar a API ({provider}): {exc}") from exc

    elapsed = time.monotonic() - started_at
    logger.info(
        "PROGRESSO_ESTUDOS.md generated successfully in %.2fs (provider=%s, model=%s).",
        elapsed,
        provider,
        model_name,
    )

    if not output_text or not output_text.strip():
        raise MarkdownGenerationError(f"A API ({provider}) retornou uma resposta vazia.")

    return strip_markdown_fences(output_text)
