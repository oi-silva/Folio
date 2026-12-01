# Tutorial de Uso — Folio (Plano de Estudos integrado ao NotebookLM)

Bem-vindo ao **Folio**! Ele foi pensado para funcionar **do seu jeito** — desde um planner/Pomodoro local minimalista até um ecossistema completo de estudos guiados por IA (**NotebookLM / Gemini / Claude / ChatGPT** + agente operador escolhido em `⚙`).

---

## 1. Escolha como quer usar

Você não precisa usar todos os recursos no primeiro dia:

| Modo | Como funciona | Precisa de API? |
|---|---|---|
| **1. Solo (Manual)** | Gerencie planos, tarefas, Pomodoro (com tempo extra `+MM:SS`), leituras e critérios direto no app. Tudo salvo automaticamente no seu computador. | Não |
| **2. Com Tutor de IA (NotebookLM / Gemini / Claude / ChatGPT)** | No início de cada estudo, clique em **Contexto da Sessão** e cole na sua IA para fazer revisão ativa e tirar dúvidas. | Não (usa sua conta normal da IA) |
| **3. Fluxo Completo (+ Agente: Antigravity / Claude Code / Cursor / Codex)** | No fim da sessão, o Tutor gera um diagnóstico estruturado com o carimbo **`Plano-alvo`** e você cola no seu agente preferido (escolhido em `⚙`) para ele atualizar tarefas, datas, leituras e relatórios automaticamente — sem nunca mexer no design do app. | Não (opcional: ativar API de Resumo Gemini, Claude ou OpenAI em `⚙`) |

---

## 2. Tour pelas Funcionalidades do Folio

### Múltiplos Planos de Estudos (Topo)
- Use o seletor **Plano ativo** no cabeçalho para separar completamente assuntos diferentes (ex.: *Pesquisa de Mestrado/Doutorado*, *Inglês*, *Concurso*, *Python*).
- Clique em **`+ Novo Plano`** para criar um novo plano (em branco ou com tarefas-modelo de tutorial) e em **`Gerenciar`** para renomear, mudar o subtítulo ou excluir.
- Cada plano fica armazenado de forma isolada em `data/plans/<plan_id>/` (fonte única de verdade para cronograma, papers, critérios de sucesso, leitura paralela e relatórios), e o botão **Contexto da Sessão** carimba automaticamente o plano ativo para evitar misturas.

### Cronograma Diário
- **Mudar status (1 clique):** clique na tag colorida da tarefa para avançar `Pendente → Em progresso → Concluída`.
- **Reordenar tarefas no mesmo dia:** use os botões **`↑` / `↓`** na própria tarefa **ou** arraste pelo ícone **`⋮⋮`** e solte antes/depois de outra tarefa dentro do mesmo dia. A nova ordem é salva automaticamente no plano.
- **Mover tarefas entre dias:** arraste pelo ícone **`⋮⋮`** e solte no card de outro dia, **ou** use o seletor de data compacto no rodapé da tarefa.
- **Empurrar pendências (Rollover):** move todas as tarefas não concluídas de dias anteriores ativos para **Hoje** (preservando IDs e minutos acumulados).
- **Arquivar dias (`Arquivar`):** oculta dias já encerrados da tela principal sem apagar o histórico. Use **Mostrar arquivados** quando quiser consultar dias antigos.
- **Comentários do dia:** o campo de texto na base de cada card cresce automaticamente conforme você digita (até um limite com rolagem) e salva sozinho ao pausar a digitação ou sair do campo.
- **Desfazer / Refazer (`↩ Desfazer`, `↪` ou `Ctrl+Z` / `Ctrl+Y`):** errou ao excluir, reordenar ou editar uma tarefa, comentário ou referência? Use os botões discretos na barra de abas (ou `Ctrl+Z` / `Ctrl+Y`, além do botão rápido **Desfazer** nas notificações) para reverter até 50 alterações no plano ativo.
- **Notas por tarefa (`+ Nota` / `💬`):** clique em **`+ Nota`** (ou em **`Editar`**) para registrar dúvidas específicas de uma tarefa. Quando há nota salva, aparece o ícone **`💬`** no topo da tarefa — e esse texto vai automaticamente junto no contexto copiado para a IA!

### Pomodoro Circular, Modo Livre & Tempo Extra (`+MM:SS`)
- **Com tarefa em foco:** clique em **`Focar`** em qualquer tarefa (ou selecione no dropdown do Pomodoro). Se a tarefa estiver `Pendente`, ela passa automaticamente para `Em progresso` ao iniciar o timer.
- **Tempo extra (`+MM:SS`) sem quebrar o foco:** quando o relógio chega a `00:00`, o Folio toca um alerta suave e **continua contando no positivo (`+00:01`, `+00:02`...)** para não interromper quem entrou em hiperfoco! Quando você clicar em **`Salvar (+Xm)`**, o **tempo total completo** (meta + tempo extra) é somado na tarefa e a **Pausa 5m** já fica pronta.
- **Modo Livre (sem tarefa):** deixe em **`Modo livre (sem tarefa)`** — ou clique novamente em **`Em foco`** / **`× Modo livre`** para soltar a tarefa atual. Funciona inclusive com tempo extra sem alterar nenhuma tarefa.
- **Duração personalizada:** altere o campo `25 min` ao lado do seletor para ajustar o bloco de foco (salvo no plano).

### Mapa de Densidade de Estudo (Cluster Explorer)
- Cada anel tracejado representa um **dia** (mostrando até **5 dias por janela**, com setas `←` / `→` quando seu plano tiver mais dias).
- Cada círculo colorido dentro do anel é uma **tarefa** (tamanho proporcional aos minutos estudados; cor indicando o status).
- **Passe o mouse** em um nó para inspecionar ID, data, minutos e nota; **clique** no nó para focar a tarefa no Pomodoro e ir direto até ela no cronograma.

### Aba `Referências & Metas`
- **Leituras (Papers):** acompanhe artigos, capítulos ou vídeos alternando o status com 1 clique (`Não iniciado → Lendo → Lido`). Os itens marcados como **`Lendo`** vão automaticamente no contexto enviado ao NotebookLM.
- **Critérios de Sucesso:** defina o que você precisa conseguir explicar ou fazer ao final do ciclo (com barra de progresso).
- **Leitura Paralela:** acompanhe capítulos de um livro ou módulos de um curso paralelo.
- **Diário de Dúvidas & Notas Estratégicas:** centralize dúvidas abertas (também incluídas no contexto da IA), sua pergunta central em 1 frase e comparações/decisões importantes.
- Tudo nessa aba é salvo exclusivamente na pasta do plano ativo (`data/plans/<plan_id>/references_data.json` e `data/plans/<plan_id>/REFERENCIAS_E_METAS.md`).

### Personalização, Escolha da IA & API de Resumo (`⚙`)
- Clique na engrenagem **`⚙`** no cabeçalho para:
  - Escolher entre as **4 paletas** (*Terracota & Limão*, *Carmin & Areia*, *Botânico & Menta*, *Cítrico & Ciano*).
  - Alternar **Modo Claro / Escuro**, **Vidro Liquid / Sutil** e **Interação do Cursor**.
  - Escolher seu **Agente de IA preferido** (**Google Antigravity**, **Claude Code**, **Cursor** ou **Codex**) — os botões do app se adaptam automaticamente (ex.: *Abrir no Antigravity*, *Abrir no Claude Code*, *Comando Claude*).
  - *(Opcional)* Configurar uma chave de **API de Resumo** (**Google Gemini gratuita**, **Anthropic Claude** ou **OpenAI**). O botão **Atualizar Resumo (API)** só aparece no cabeçalho quando você salva uma chave — e serve apenas para reescrever o resumo de progresso sem precisar abrir um agente.

---

## 3. Como usar o Tutor de IA (NotebookLM, Gemini, Claude ou ChatGPT)

### Ensinando o Tutor (`Guia para IA`)
1. Clique em **`?`** (aba *2. Estudar com Tutor*) ou em **`⚙ → Guia para IA`** e copie o guia.
   - **No NotebookLM:** suba o guia (ou o arquivo `docs/GUIA_NOTEBOOKLM.md`) **1 única vez** como fonte do seu caderno.
   - **No Gemini, Claude ou ChatGPT:** cole o guia na **1ª mensagem de cada chat novo** para ativar o modo tutor.
   - Esse guia ensina a IA a cobrar aprendizagem ativa e a devolver, ao final da sessão, um **diagnóstico estruturado** (com `Plano-alvo`) pronto para o seu agente atualizar tarefas, datas, leituras, critérios e dúvidas!

### Rotina de cada sessão de estudos
1. **Antes de começar:** clique em **`Contexto da Sessão`** no Folio e cole no chat do Tutor.
   - A IA recebe automaticamente o identificador **`- **Plano ativo:** Nome (plan-XXX)`**, seu progresso macro, as tarefas de *ontem, hoje e amanhã* (ignorando dias arquivados), notas por tarefa (`💬`), leituras em andamento e seu diário de dúvidas.
2. **Durante o estudo:** use o Pomodoro no Folio (deixando correr o tempo extra `+MM:SS` se estiver no ritmo) enquanto discute e anota dúvidas.
3. **Ao encerrar a sessão:** peça o resumo de fechamento (o rodapé do contexto já instrui isso). O Tutor gera um bloco pronto para colar no seu agente mantendo o mesmo `Plano-alvo`.

---

## 4. Como usar o Agente (Antigravity, Claude Code, Cursor ou Codex) do ZERO

Mesmo se você nunca usou IA por linha de comando, o Folio já inclui arquivos de proteção automática na pasta dos seus planos (`AGENT_RULES.md`, `AGENTS.md`, `CLAUDE.md` e `.agents/rules/folio-operator.md`). Assim que o agente abre a pasta do Folio, ele **carrega as regras sozinho**, lê `data/plans.json` para não misturar planos e fica **proibido de mexer no código, no visual do app ou em `data/.backups/`** — editando apenas a pasta do plano-alvo (`data/plans/<plan_id>/`) e `docs/CHANGELOG_IA.md`.

### Passo a passo
1. Clique em **`?`** (aba *3. Atualizar com Agente*) ou em **`⚙`** e clique em **`Abrir no Antigravity`** *(ou no agente escolhido em `⚙`)*. Se ainda não tiver instalado, o Folio mostra o link oficial de instalação ou abre a pasta manualmente.
2. **Cole o diagnóstico gerado pelo Tutor** (ou peça em português normal, como *"crie um plano de 2 semanas para..."*).
3. **Sincronize com 1 clique no Folio:** ao voltar para a janela do Folio, aparece automaticamente o aviso **"Atualização detectada"** — clique em **Atualizar agora**, sem precisar reiniciar o app.

### Prompt manual (quando você estudou sem Tutor e só quer atualizar relatórios)
Clique no botão **`Comando <Agente>`** no topo do Folio e cole no seu agente. Ele já inclui automaticamente a pasta do seu Folio e o plano ativo:
> *"Localize a pasta do meu Folio (`<pasta do seu Folio>`), identifique o plano-alvo (`<Nome do Plano> (<plan_id>)`) e siga rigorosamente `AGENT_RULES.md` (sem alterar código, design do app ou outros planos) para atualizar o plano e os relatórios em `data/plans/<plan_id>/`."*

### Se o agente não estiver com a pasta do Folio aberta como workspace
Basta acrescentar o caminho padrão do seu Folio na primeira linha do prompt (por exemplo, `Documentos\Folio` no `Folio.exe`, ou `C:\Users\<seu-usuario>\Folio` se usou o instalador `Instalar_Folio.bat`):
> *"O projeto Folio está na pasta `C:\Users\<seu-usuario>\Documents\Folio`. Leia `AGENT_RULES.md` lá dentro e aplique o diagnóstico abaixo:"*

---

## 5. Dicas de Backup e Segurança

- **Backups automáticos integrados (`data/.backups/`):** antes de salvar alterações ou excluir um plano, o Folio guarda automaticamente cópias de segurança rotativas (até 5 snapshots por plano em `data/.backups/<plan_id>/`), além de manter arquivos migrados de versões antigas em `data/.backups/legacy-root-migration/`.
- **Cópia simples da pasta (sem precisar de Git):** para guardar seus planos na nuvem ou em outro computador, basta copiar a pasta **`Documentos\Folio`** (ou apenas a subpasta **`data/`**) para um pendrive, OneDrive ou Google Drive.
- **Desinstalação segura:** se um dia rodar `Desinstalar_Folio.bat`, mantenha marcada a opção de **salvar backup de `data/` e `docs/` na Área de Trabalho** para nunca perder seus planos.
- *(Opcional / Avançado)* **GitHub Privado:** se você já usa Git, pode conectar sua pasta do Folio a um repositório **privado** no GitHub para versionamento manual. O `.gitignore` já protege `.env`, `data/.backups/` e preferências locais.
