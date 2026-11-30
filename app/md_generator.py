"""Optional Gemini API integration to regenerate docs/PROGRESSO_ESTUDOS.md."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

from app.models import StudyData

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
PLACEHOLDER_API_KEY = "your_gemini_api_key_here"
API_TIMEOUT_SECONDS = 25.0

# Use uvicorn's error logger so diagnostic lines always appear in the server console
logger = logging.getLogger("uvicorn.error")


class MissingApiKeyError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or still set to the example placeholder."""


class MarkdownGenerationError(RuntimeError):
    """Raised when the Gemini API call fails or returns empty content."""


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


def generate_progress_markdown(
    study_data: StudyData,
    agent_rules_path: Path,
    env_path: Path | None = None,
) -> str:
    """Generate an updated PROGRESSO_ESTUDOS.md using the Gemini Interactions API."""
    dotenv_map = (
        dotenv_values(env_path) if (env_path is not None and env_path.exists()) else {}
    )

    # Prefer process environment variables, falling back to live .env file values
    api_key = (os.getenv("GEMINI_API_KEY") or dotenv_map.get("GEMINI_API_KEY") or "").strip()
    if not api_key or api_key == PLACEHOLDER_API_KEY:
        raise MissingApiKeyError(
            "GEMINI_API_KEY não configurada no arquivo .env. "
            "Configure a chave para atualização automática ou utilize o fluxo via Antigravity."
        )

    model_name = (
        os.getenv("GEMINI_MODEL")
        or dotenv_map.get("GEMINI_MODEL")
        or DEFAULT_GEMINI_MODEL
    ).strip() or DEFAULT_GEMINI_MODEL
    agent_rules_text = (
        agent_rules_path.read_text(encoding="utf-8") if agent_rules_path.exists() else ""
    )
    metrics = compute_study_metrics(study_data)
    today_iso = datetime.now().strftime("%Y-%m-%d")

    system_instruction = (
        "Você é o Operador do Plano de Estudos do AI-Guided Study Tracker. "
        "Gere exclusivamente o conteúdo final em Markdown de docs/PROGRESSO_ESTUDOS.md "
        "seguindo rigorosamente a Seção 3 de AGENT_RULES.md. "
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
    logger.info("Generating PROGRESSO_ESTUDOS.md via Gemini API (model=%s)...", model_name)

    try:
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
        output_text = interaction.output_text
    except Exception as exc:  # pragma: no cover - defensive wrapper for SDK/network errors
        elapsed = time.monotonic() - started_at
        logger.error("Gemini API call failed after %.2fs (model=%s): %s", elapsed, model_name, exc)
        raise MarkdownGenerationError(f"Falha ao chamar a API do Gemini: {exc}") from exc

    elapsed = time.monotonic() - started_at
    logger.info("PROGRESSO_ESTUDOS.md generated successfully in %.2fs (model=%s).", elapsed, model_name)

    if not output_text or not output_text.strip():
        raise MarkdownGenerationError("A API do Gemini retornou uma resposta vazia.")

    return strip_markdown_fences(output_text)
