# Tutorial de Uso — Folio (Plano de Estudos integrado ao NotebookLM)

Bem-vindo ao **Folio**! Ele foi pensado para funcionar **do seu jeito** — desde um planner/Pomodoro local minimalista até um ecossistema completo de estudos guiados por IA (**NotebookLM / Gemini** + **Google Antigravity**).

---

## 1. Escolha como quer usar

Você não precisa usar todos os recursos no primeiro dia:

| Modo | Como funciona | Precisa de IA / API? |
|---|---|---|
| **1. Solo (Manual)** | Gerencie planos, tarefas, Pomodoro, papers e critérios direto pela interface. Tudo salvo em JSON local. | Não |
| **2. Com Tutor de IA (NotebookLM / Gemini / ChatGPT)** | No início de cada estudo, clique em **Copiar Contexto da Sessão** e cole na sua IA para fazer revisão ativa e tirar dúvidas. | Não (usa sua conta normal do NotebookLM/Gemini) |
| **3. Fluxo Completo (Folio + NotebookLM + Antigravity)** | Ao fim da sessão, o NotebookLM gera um diagnóstico estruturado e você cola no **Antigravity** para ele atualizar tarefas, datas, papers, critérios e relatórios automaticamente. | Não precisa de API paga (opcional usar Gemini API gratuita em `⚙`) |

---

## 2. Tour pelas Funcionalidades do Folio

### Múltiplos Planos de Estudos (Topo)
- Use o seletor **Plano ativo** no cabeçalho para separar completamente assuntos diferentes (ex.: *Pesquisa de Mestrado/Doutorado*, *Inglês*, *Concurso*, *Python*).
- Clique em **`+ Novo Plano`** para criar um novo plano (em branco ou com tarefas-modelo de tutorial) e em **`Gerenciar`** para renomear, mudar o subtítulo ou excluir.
- Cada plano mantém isolados seu próprio cronograma, papers, critérios de sucesso, leitura paralela e relatórios de progresso.

### Cronograma Diário
- **Mudar status (1 clique):** clique na tag colorida da tarefa para avançar `Pendente → Em progresso → Concluída`.
- **Mover tarefas entre dias:** arraste pelo ícone **`⋮⋮`** e solte no card de outro dia, **ou** use o seletor de data compacto no rodapé da tarefa.
- **Empurrar pendências (Rollover):** move todas as tarefas não concluídas de dias anteriores ativos para **Hoje** (preservando IDs e minutos acumulados).
- **Arquivar dias (`Arquivar`):** oculta dias já encerrados da tela principal sem apagar o histórico. Use **Mostrar arquivados** quando quiser consultar dias antigos.
- **Comentários do dia:** o campo de texto na base de cada card cresce automaticamente conforme você digita (até um limite com rolagem) e salva sozinho ao pausar a digitação ou sair do campo.
- **Notas por tarefa (`+ Nota` / `💬`):** clique em **`+ Nota`** (ou em **`Editar`**) para registrar dúvidas específicas de uma tarefa. Quando há nota salva, aparece o ícone **`💬`** no topo da tarefa — e esse texto vai automaticamente junto no contexto copiado para a IA!

### Pomodoro Circular & Modo Livre
- **Com tarefa em foco:** clique em **`Focar`** em qualquer tarefa (ou selecione no dropdown do Pomodoro). Se a tarefa estiver `Pendente`, ela passa automaticamente para `Em progresso` ao iniciar o timer. Ao concluir o ciclo ou clicar em **`Finalizar / Salvar`**, os minutos decorridos (arredondados a partir de 30s) são somados à tarefa e salvos.
- **Modo Livre (sem tarefa):** basta deixar em **`Modo livre (sem tarefa)`** — ou clicar novamente em **`Em foco`** / **`× Modo livre`** para soltar a tarefa atual. Você usa o timer, o alerta sonoro e a **Pausa 5m** livremente sem alterar o tempo de nenhuma tarefa.
- **Duração personalizada:** altere o campo `25 min` ao lado do seletor para ajustar o bloco de foco (o valor fica salvo no plano).

### Mapa de Densidade de Estudo (Cluster Explorer)
- Cada anel tracejado representa um **dia** (mostrando até **5 dias por janela**, com setas `←` / `→` quando seu plano tiver mais dias).
- Cada círculo colorido dentro do anel é uma **tarefa** (tamanho proporcional aos minutos estudados; cor indicando o status).
- **Passe o mouse** em um nó para inspecionar ID, data, minutos e nota; **clique** no nó para focar a tarefa no Pomodoro e ir direto até ela no cronograma.

### Aba `Referências & Metas`
- **Leituras (Papers):** acompanhe artigos, capítulos ou vídeos alternando o status com 1 clique (`Não iniciado → Lendo → Lido`). Os itens marcados como **`Lendo`** vão automaticamente no contexto enviado ao NotebookLM.
- **Critérios de Sucesso:** defina o que você precisa conseguir explicar ou fazer ao final do ciclo (com barra de progresso).
- **Leitura Paralela:** acompanhe capítulos de um livro ou módulos de um curso paralelo.
- **Diário de Dúvidas & Notas Estratégicas:** centralize dúvidas abertas (também incluídas no contexto da IA), sua pergunta central em 1 frase e comparações/decisões importantes.
- Tudo nessa aba é salvo em `data/references_data.json` e espelhado automaticamente em `docs/REFERENCIAS_E_METAS.md`.

### Personalização & Gemini API (`⚙`)
- Clique na engrenagem **`⚙`** no cabeçalho para:
  - Escolher entre as **4 paletas** (*Terracota & Limão*, *Carmin & Areia*, *Botânico & Menta*, *Cítrico & Ciano*).
  - Alternar **Modo Claro / Escuro**, **Vidro Liquid / Sutil** e **Interação do Cursor**.
  - *(Opcional)* Colar sua chave gratuita da **Gemini API** (gerada no [Google AI Studio](https://aistudio.google.com/api-keys) em um projeto no **Nível gratuito**, sem cartão/cobrança) para habilitar o botão **Atualizar MD (API)**.

---

## 3. Como usar o NotebookLM (ou qualquer IA) como Tutor Pedagógico

### Configuração única (1 vez por caderno no NotebookLM)
1. Crie um caderno no **NotebookLM** para o seu tema de estudos e suba seus PDFs, artigos, slides ou anotações.
2. Suba também o arquivo **`docs/GUIA_NOTEBOOKLM.md`** como uma fonte no NotebookLM *(ou clique em **`Guia para IA`** no Folio → **Copiar Guia Completo** e cole no início da conversa se estiver usando Gemini, ChatGPT ou Claude)*.
   - Esse guia ensina a IA a cobrar aprendizagem ativa e a gerar, ao final da sessão, um **bloco estruturado pronto para o Antigravity**, incluindo tarefas, datas, arquivamento de dias **e também** novos papers, status de leitura, critérios de sucesso, capítulos e dúvidas!

### Rotina de cada sessão de estudos
1. **Antes de começar:** clique em **`Contexto da Sessão`** no Folio e cole no chat do NotebookLM.
   - A IA recebe automaticamente seu progresso macro, as tarefas de *ontem, hoje e amanhã* (ignorando dias arquivados), notas por tarefa (`💬`), papers em status `Lendo` e seu diário de dúvidas.
2. **Durante o estudo:** use o Pomodoro no Folio enquanto discute, responde perguntas de recall e anota dúvidas nos comentários do dia ou da tarefa.
3. **Ao encerrar a sessão:** peça ao NotebookLM o resumo de fechamento (o rodapé do contexto já instrui isso automaticamente). Ele vai devolver um bloco pronto com `[Concluído]`, `[Atualizar / Reagendar]`, `[Novas Tarefas]`, `[Arquivar Dias]`, `[Referências, Critérios & Metas]`, `[Dificuldades Identificadas]` e `[Próximos Passos]`.

---

## 4. Como usar um Antigravity aberto do ZERO (que nunca viu o app)

Se você abrir uma nova conversa no **Google Antigravity** (ou outro agente de código como Claude Code / Cursor) que nunca viu o Folio antes, **você não precisa explicar como o app funciona** — toda a arquitetura e as regras já estão documentadas em **`AGENT_RULES.md`** na raiz do projeto!

### Passo a passo
1. **Aponte a pasta instalada do Folio** como workspace do Antigravity *(no Windows 11 padrão: `C:\Users\<seu-usuario>\Folio`, ou `/mnt/c/Users/<seu-usuario>/Folio` se o agente estiver no WSL)*.
2. **Cole o bloco gerado pelo NotebookLM** diretamente no chat do Antigravity!
   - O bloco gerado pelo NotebookLM já começa com:
     > *"Aplique o diagnóstico pedagógico abaixo no Folio seguindo rigorosamente `AGENT_RULES.md`..."*
   - O Antigravity lê `AGENT_RULES.md`, atualiza `data/study_data.json`, `data/references_data.json` (se houver mudanças em papers/critérios/dúvidas), espelha no plano ativo em `data/plans/`, regenera `docs/PROGRESSO_ESTUDOS.md` e `docs/REFERENCIAS_E_METAS.md`, anota em `docs/CHANGELOG_IA.md` e faz o commit no Git.
3. **Veja na hora no Folio:** basta apertar **`F5`** dentro da janela do Folio (ou reabrir o app) — **não precisa reiniciar servidor nenhum**.

### Prompt manual (quando você estudou sem o NotebookLM e só quer atualizar relatórios)
Clique no botão **`Comando Antigravity`** no topo do Folio e cole no Antigravity. Ele copia:
> *"Leia `data/study_data.json` e `data/references_data.json` e atualize `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md` e `docs/CHANGELOG_IA.md` seguindo rigorosamente `AGENT_RULES.md`. Em seguida, faça commit das alterações."*

### Se o Antigravity não estiver com a pasta do Folio aberta como workspace
Basta acrescentar o caminho na primeira linha do prompt:
> *"O projeto Folio está na pasta `C:\Users\<seu-usuario>\Folio` (ou `/mnt/c/Users/<seu-usuario>/Folio`). Leia `AGENT_RULES.md` lá dentro e aplique o diagnóstico abaixo:"*

---

## 5. Dicas de Backup e Versionamento

- **GitHub Privado:** vale conectar a pasta do Folio a um repositório **privado** no GitHub para ter backup histórico de todo o seu aprendizado (`git push` no fim da semana). O arquivo `.env` (onde fica sua chave opcional da Gemini API) já está protegido no `.gitignore`.
- **Desinstalação segura:** se um dia rodar `Desinstalar_Folio.bat`, mantenha marcada a opção de **salvar backup de `data/` e `docs/` na Área de Trabalho** para nunca perder seus planos.
