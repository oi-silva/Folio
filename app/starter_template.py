"""Starter onboarding template generator with dynamic relative dates (yesterday, today, tomorrow)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any


def build_starter_study_data(project_name: str = "Bem-vindo ao Folio") -> dict[str, Any]:
    """Build an interactive tutorial study_data.json anchored to the current local date."""
    now = datetime.now()
    yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    today = now.strftime("%Y-%m-%d")
    tomorrow = (now + timedelta(days=1)).strftime("%Y-%m-%d")

    return {
        "meta": {
            "project_name": project_name,
            "last_updated": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "pomodoro_minutes": 25,
        },
        "days": [
            {
                "date": yesterday,
                "hidden": False,
                "comments": "Dica: este campo cresce automaticamente conforme você escreve! Teste clicar em 'Empurrar pendências' no topo para mover a tarefa pendente daqui para Hoje.",
                "tasks": [
                    {
                        "id": "t-001",
                        "title": "Conhecer o ciclo de status (clique na tag ao lado)",
                        "description": "Clique no botão de status para alternar rapidamente entre Pendente → Em progresso → Concluída.",
                        "comments": "Exemplo de nota por tarefa! Quando uma tarefa tem comentário, aparece este ícone 💬 e o texto vai junto para o NotebookLM.",
                        "status": "done",
                        "time_spent_minutes": 15,
                    },
                    {
                        "id": "t-002",
                        "title": "Testar 'Empurrar pendências' ou arrastar esta tarefa",
                        "description": "Você pode arrastar pelo ícone ⋮⋮ para outro dia ou clicar no botão 'Empurrar pendências' para trazer tudo para Hoje.",
                        "comments": "",
                        "status": "pending",
                        "time_spent_minutes": 0,
                    },
                ],
            },
            {
                "date": today,
                "hidden": False,
                "comments": "Aqui ficam suas anotações e travas do dia. Tudo é salvo automaticamente no seu computador.",
                "tasks": [
                    {
                        "id": "t-003",
                        "title": "Testar o Pomodoro (em foco, modo livre ou tempo extra +MM:SS)",
                        "description": "Clique em 'Focar' para vincular esta tarefa ao Pomodoro. Se passar da meta em 00:00, o relógio continua contando tempo extra (+00:01...) e soma tudo ao finalizar!",
                        "comments": "",
                        "status": "in_progress",
                        "time_spent_minutes": 10,
                    },
                    {
                        "id": "t-004",
                        "title": "Escolher seu tema e sua IA favorita na engrenagem (⚙)",
                        "description": "Abra ⚙ no topo para testar as 4 paletas, Modo Escuro, escolher seu agente preferido (Antigravity, Claude Code, Cursor ou Codex) e opcionalmente ativar a API de resumo.",
                        "comments": "",
                        "status": "pending",
                        "time_spent_minutes": 0,
                    },
                    {
                        "id": "t-005",
                        "title": "Copiar contexto para o NotebookLM, Gemini, Claude ou ChatGPT",
                        "description": "Use 'Contexto da Sessão' no topo antes de estudar e abra '?' quando quiser copiar o Guia para IA ou conectar seu agente.",
                        "comments": "",
                        "status": "pending",
                        "time_spent_minutes": 0,
                    },
                ],
            },
            {
                "date": tomorrow,
                "hidden": False,
                "comments": "",
                "tasks": [
                    {
                        "id": "t-006",
                        "title": "Criar seu primeiro plano real de estudos",
                        "description": "Use o seletor de planos no cabeçalho ('+ Novo Plano') para separar matérias, projetos ou concursos.",
                        "comments": "",
                        "status": "pending",
                        "time_spent_minutes": 0,
                    }
                ],
            },
        ],
    }


def build_starter_references_data() -> dict[str, Any]:
    """Build tutorial companion references (papers, criteria, book chapters, doubts)."""
    return {
        "papers": [
            {
                "id": "p-001",
                "title": "Exemplo: Artigo ou capítulo introdutório do seu tema (clique no status ao lado)",
                "status": "reading",
                "optional": False,
            },
            {
                "id": "p-002",
                "title": "Exemplo: Leitura complementar opcional",
                "status": "not_started",
                "optional": True,
            },
        ],
        "criteria": [
            {
                "id": "c-001",
                "title": "Testei alternar entre Cronograma Diário e a aba Referências & Metas",
                "done": False,
            },
            {
                "id": "c-002",
                "title": "Personalizei minha paleta favorita na engrenagem ⚙",
                "done": False,
            },
            {
                "id": "c-003",
                "title": "Criei meu plano real de estudos pelo seletor de planos no topo",
                "done": False,
            },
        ],
        "book_title": "Livro ou Curso Paralelo (editável)",
        "book_chapters": [
            {"id": "b-001", "title": "1. Fundamentos e vocabulário inicial", "done": True},
            {"id": "b-002", "title": "2. Conceitos centrais e prática guiada", "done": False},
            {"id": "b-003", "title": "3. Revisão ativa e síntese", "done": False},
        ],
        "doubts": "Use este espaço como diário de dúvidas abertas — ele vai automaticamente junto no Contexto da Sessão copiado para o NotebookLM!",
        "decision_question": "",
        "decision_families": "",
    }


def build_starter_progress_md(project_name: str = "Bem-vindo ao Folio") -> str:
    """Build the initial PROGRESSO_ESTUDOS.md matching build_starter_study_data."""
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    return (
        f"# Progresso de Estudos — {project_name}\n"
        f"*Última atualização: {today}*\n\n"
        "## 1. Métricas Gerais\n"
        "- **Tarefas concluídas:** 1 / 6 (17%)\n"
        "- **Tempo total registrado:** 0h 25m\n"
        "- **Dias ativos (não ocultos):** 3\n\n"
        "## 2. Tópicos Concluídos\n"
        f"- **[{yesterday}] Conhecer o ciclo de status (clique na tag ao lado)** (`15m`) — Tarefa modelo demonstrando conclusão e notas por tarefa.\n\n"
        "## 3. Pendências e Gargalos\n"
        f"- **[{yesterday}] Testar 'Empurrar pendências' ou arrastar esta tarefa** (`pending`, `0m` gastos) — Pronta para testar o envio de pendências para Hoje.\n"
        f"- **[{today}] Testar o Pomodoro (em foco, modo livre ou tempo extra +MM:SS)** (`in_progress`, `10m` gastos) — Em andamento.\n"
        f"- **[{today}] Escolher seu tema e sua IA favorita na engrenagem (⚙)** (`pending`, `0m` gastos) — Pendente.\n"
        f"- **[{today}] Copiar contexto para o NotebookLM, Gemini, Claude ou ChatGPT** (`pending`, `0m` gastos) — Pendente.\n"
        f"- **[{tomorrow}] Criar seu primeiro plano real de estudos** (`pending`, `0m` gastos) — Planejada para amanhã.\n\n"
        "## 4. Dificuldades Recorrentes\n"
        "Nenhuma dificuldade registrada até o momento.\n\n"
        "## 5. Foco Recomendado para a Próxima Sessão\n"
        "- Explorar as interações básicas do Folio (Pomodoro, notas por tarefa, temas e guia para IA).\n"
        "- Criar o primeiro plano real de estudos pelo seletor de planos no cabeçalho.\n"
    )


def build_starter_references_md(refs: dict[str, Any] | None = None) -> str:
    """Render docs/REFERENCIAS_E_METAS.md using only Python stdlib (no Pydantic dependency)."""
    data = refs if refs is not None else build_starter_references_data()
    status_pt = {"not_started": "não iniciado", "reading": "lendo", "read": "lido"}
    today = datetime.now().strftime("%Y-%m-%d")

    lines = [
        "# Referências, Critérios e Metas",
        f"*Última atualização: {today}*",
        "",
        "## 1. Leituras (Papers)",
        "",
        "| # | Referência | Status |",
        "|---|---|---|",
    ]
    for idx, paper in enumerate(data.get("papers", []), start=1):
        opt = " *(opcional)*" if paper.get("optional") else ""
        st = status_pt.get(paper.get("status", "not_started"), "não iniciado")
        lines.append(f"| {idx} | {paper['title']}{opt} | `{st}` |")

    lines.extend(["", "## 2. Critérios de Sucesso", ""])
    for item in data.get("criteria", []):
        mark = "x" if item.get("done") else " "
        lines.append(f"- [{mark}] {item['title']}")

    book_title = data.get("book_title", "Livro de referência (paralelo)")
    lines.extend(["", f"## 3. {book_title}", ""])
    for ch in data.get("book_chapters", []):
        mark = "x" if ch.get("done") else " "
        lines.append(f"- [{mark}] {ch['title']}")

    lines.extend(
        [
            "",
            "## 4. Diário de Dúvidas & Notas Estratégicas",
            "",
            "### Diário de Dúvidas",
            (data.get("doubts") or "").strip() or "_Nenhuma dúvida registrada._",
            "",
            "### Pergunta Central / Objetivo do Ciclo",
            (data.get("decision_question") or "").strip() or "_A definir._",
            "",
            "### Decisões, Hipóteses ou Comparações-Chave",
            (data.get("decision_families") or "").strip() or "_A definir._",
            "",
        ]
    )
    return "\n".join(lines)
