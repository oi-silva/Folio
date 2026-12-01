# Changelog

Todas as mudanças relevantes no **Folio** são documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto adota [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Planejado
- Suporte bilíngue na interface (`PT-BR` e `EN`) com seletor em Configurações.
- Documentação em inglês (`README.en.md` e tutorial em inglês).
- Exportação de estatísticas semanais de estudo.

## [1.2.0] - 2026-12-01

### Adicionado
- **Isolamento Multi-Plano (Fonte Única de Verdade):** cada plano agora vive exclusivamente em `data/plans/<plan_id>/`, eliminando os espelhos duplicados na raiz e prevenindo misturas ou sobrescritas entre planos por agentes de IA ou race conditions da interface.
- **Migração automática segura:** arquivos legados pré-existentes na raiz são migrados com segurança para `data/plans/<plan_id>/` e preservados em `data/.backups/legacy-root-migration/`.
- **Backups rotativos automáticos (`data/.backups/<plan_id>/`):** até 5 snapshots por plano salvos automaticamente antes de gravações ou exclusões.
- **Carimbo `Plano-alvo` + Trava Anti-Mistura:** `Contexto da Sessão`, `docs/GUIA_NOTEBOOKLM.md`, `AGENT_RULES.md`, `AGENTS.md`, `CLAUDE.md` e `.agents/rules/folio-operator.md` passam a exigir conferência explícita do plano-alvo antes de editar.
- **Ordenação de tarefas dentro do mesmo dia:** botões **`↑` / `↓`** e **arrastar e soltar** na mesma lista, mantendo a ordem persistida no plano sem afetar outros dias ou planos.
- **Desfazer (`↩`) e Refazer (`↪`) global (`Ctrl+Z` / `Ctrl+Y`):** histórico unificado de até 50 passos por plano cobrindo qualquer edição (tarefas, descrições, posicionamento, comentários agrupados por edição, Pomodoro e aba Referências & Metas) + ação rápida **Desfazer** direto nos toasts de ações sensíveis.
- **Suíte ampliada para 50 testes automatizados** (`tests/test_api.py` + `tests/test_packaging_and_sync.py`) cobrindo isolamento multi-plano, backups rotativos, migração legada, ordenação de tarefas, restauração de snapshots Undo/Redo, Pomodoro, multi-IA e empacotamento/instalador Windows.

### Corrigido
- `DELETE /api/plans/{plan_id}` agora retorna `404` para IDs inexistentes/inválidos antes de validar se é o único plano restante (`400`).
- Commit/rollback atômico em `loadInitialData()` e preservação do `loadedPlanId` em `openPlanModal` / `renderPlansSwitcher` e gravações (`?plan_id=...`).
- Melhorias no instalador/desinstalador Windows (`utf-16` com BOM nos scripts `.vbs` para caminhos com acentos, `cwd` no diretório pai na limpeza do desinstalador e suporte a OneDrive Desktop).

## [1.1.0] - 2026-11-30

### Adicionado
- **Pomodoro com Tempo Extra Positivo (`+MM:SS`):** ao cruzar `00:00` no modo Foco, o Folio toca o aviso suave e continua contando tempo extra (`+00:01`, `+00:02`...) para não interromper sessões em fluxo, somando o tempo total real (`meta + extra`) ao finalizar.
- **Escolha Multi-IA nas Configurações (`⚙`):**
  - Seletor de **Agente Operador preferido** (*Google Antigravity*, *Claude Code*, *Cursor* ou *Codex*) com adaptação dinâmica dos botões (`Abrir no <Agente>`, `Comando <Agente>`) e abertura direta na pasta do Folio (`POST /api/open-agent`) com fallback amigável de instalação.
  - Suporte a múltiplos provedores na **API de Resumo** (*Google Gemini*, *Anthropic Claude* e *OpenAI ChatGPT*) sem dependências extras no `Folio.exe`.
- **Proteção automática de código e design para agentes de IA:** adição da Seção 0 em `AGENT_RULES.md` e criação de `AGENTS.md`, `CLAUDE.md` e `.agents/rules/folio-operator.md` (empacotados também no `Folio.exe`).
- **Novo modal Bem-vindo (`?`):** redesenhado em 3 abas progressivas diferenciando claramente Folio, Tutor de IA, Agente Operador e API de Resumo, com chip copiável de 1º comando de apresentação.

### Melhorado
- **Cabeçalho principal mais limpo:** `Guia para IA` movido para a aba Tutor no `?` e `⚙`, e `Atualizar Resumo (API)` exibido automaticamente apenas quando uma chave estiver salva.
- **Sincronia bidirecional do nome do plano:** removida a caixa duplicada em `⚙`; renomear pelo título ou por `Gerenciar` mantém `plans.json` e `study_data.json` sempre alinhados.
- **Correções:** ajustada a referência da Seção 5 de `AGENT_RULES.md` no prompt de resumo (`app/md_generator.py`), padronizado o título da janela para `Folio` e corrigido o nome da aba `Referências & Metas` no template inicial.

## [1.0.0] - 2026-11-30

### Adicionado
- **Interface Liquid Glass** com 4 paletas autorais (*Terracota & Limão*, *Carmin & Areia*, *Botânico & Menta* e *Cítrico & Ciano*) nos modos **Claro** e **Escuro**.
- **Dashboard diário e Explorador de Clusters** (ciclos de 5 dias) com adição/exclusão rápida de tarefas e notas expansíveis (`💬`) por tarefa.
- **Timer Pomodoro circular** com suporte a modo livre (sem vincular a uma tarefa específica) e registro automático de minutos estudados.
- **Aba Referências & Metas** para gerenciar leitura paralela, referências bibliográficas por área/prioridade e critérios de conclusão.
- **Gerenciador de Múltiplos Planos** com isolamento em `data/plans/<id>/` e espelhamento automático para `data/` e `docs/`.
- **Sincronização automática em Markdown** (`docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`, `docs/CHANGELOG_IA.md`) pronta para uso no NotebookLM e com assistentes de IA.
- **Assistente Gemini opcional** (SDK `google-genai`) para consultar progresso e sugerir ajustes de plano via modal de IA.
- **App Desktop Windows 11** via `pywebview` com sincronização ao vivo da barra de título DWM com o tema escolhido, executável portátil único (`Folio.exe`) com seletor de pasta na primeira execução e instalador gráfico opcional.
- **Tutorial interativo integrado** (`?`) com persistência em disco das preferências de interface (`data/ui_prefs.json`).
- **Suíte de testes automatizados** (`pytest`) e workflows de CI e Release no GitHub Actions.
