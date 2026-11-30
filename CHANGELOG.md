# Changelog

Todas as mudanças relevantes no **Folio** são documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto adota [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Planejado
- Suporte bilíngue na interface (`PT-BR` e `EN`) com seletor em Configurações.
- Documentação em inglês (`README.en.md` e tutorial em inglês).
- Exportação de estatísticas semanais de estudo.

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
