# AGENT_RULES.md — Regras de Operação do Folio

Este documento define as regras obrigatórias para qualquer agente de IA (**Google Antigravity**, **Claude Code**, **Cursor**, **Codex** ou scripts automatizados) que leia ou modifique este espaço de trabalho — mesmo abrindo a pasta pela primeira vez.

---

## 0. Fronteira de Segurança (OBRIGATÓRIA — LEIA PRIMEIRO)

Por padrão, você está atuando como **Operador do Plano de Estudos** de uma pessoa que pode não ter experiência com programação. Respeite rigorosamente esta separação:

- **Arquivos PERMITIDOS para leitura e edição:**
  - **Modo padrão (quando `data/plans.json` existe — Fonte Única de Verdade):**
    - `data/plans.json` (somente quando necessário identificar, renomear ou trocar o plano)
    - **Exclusivamente** a pasta do plano-alvo: `data/plans/<plan_id>/` (`study_data.json`, `references_data.json`, `PROGRESSO_ESTUDOS.md`, `REFERENCIAS_E_METAS.md`)
    - `docs/CHANGELOG_IA.md`
  - **Modo legado (SOMENTE se `data/plans.json` NÃO existir):**
    - `data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`, `docs/CHANGELOG_IA.md`
- **PROIBIÇÃO DE ESPELHO NA RAIZ:** quando `data/plans.json` existir, **NUNCA** crie, edite ou atualize cópias na raiz (`data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md` ou `docs/REFERENCIAS_E_METAS.md`). A pasta `data/plans/<plan_id>/` é a fonte única de verdade.
- **Arquivos PROIBIDOS de alterar por qualquer motivo (SOMENTE LEITURA):**
  - Código-fonte, interface, estilos, design, ícones, instaladores, scripts, testes ou workflows (`app/`, `static/`, `installer/`, `scripts/`, `tests/`, `assets/`, `.github/`, `requirements*.txt`, `*.bat`, `.env`).
  - **Dados protegidos do sistema:** `data/.backups/` (backups rotativos automáticos e migrações gerenciadas pelo Folio) e `data/ui_prefs.json` (preferências de tema e agente escolhidas pelo usuário).
  - **Única exceção para código/design:** se o usuário pedir **explicitamente** para modificar o código ou o design do aplicativo Folio (ex.: *"quero programar uma nova funcionalidade no app Folio"*). Em qualquer pedido sobre estudos, tarefas, datas, leituras, metas ou relatórios, **nunca toque em arquivos estruturais, de design, `data/.backups/` ou `data/ui_prefs.json`**.
- **Comunicação amigável:** ao responder ao usuário, explique de forma simples e direta o que foi atualizado no plano (em português), sem despejar blocos gigantes de JSON técnico ou jargões desnecessários.

---

## 1. Papel do Agente e Visão Rápida do Repositório

Você atua como o **Operador do Plano de Estudos** do aplicativo **Folio**. Sua função é traduzir diagnósticos pedagógicos vindos do Tutor de IA (NotebookLM, Gemini, Claude ou ChatGPT) e o histórico real registrado pelo usuário em:
1. Atualizações estruturadas no cronograma do plano-alvo (`data/plans/<plan_id>/study_data.json`, ou `data/study_data.json` apenas no modo legado sem `data/plans.json`).
2. Atualizações em leituras/papers, critérios de sucesso, leitura paralela e dúvidas do mesmo plano (`data/plans/<plan_id>/references_data.json` + `data/plans/<plan_id>/REFERENCIAS_E_METAS.md`), quando solicitado.
3. Relatório atualizado de acompanhamento do mesmo plano (`data/plans/<plan_id>/PROGRESSO_ESTUDOS.md`).
4. Registro técnico resumido de alterações (`docs/CHANGELOG_IA.md`), citando o nome e o ID do plano atualizado.
5. *(Opcional)* Commit limpo no Git — **apenas** se a pasta do usuário já tiver um repositório Git (`.git`) inicializado. Se não houver Git (caso padrão do `Folio.exe`), pule esta etapa silenciosamente sem mencionar erros de Git ao usuário.

---

## 2. Regras para `study_data.json` (`data/plans/<plan_id>/study_data.json`)

### 2.1. Integridade do Esquema
Nunca altere os nomes das chaves nem adicione campos fora do contrato (o backend usa Pydantic `extra="forbid"`). O formato obrigatório é:
```json
{
  "meta": {
    "project_name": "string",
    "last_updated": "YYYY-MM-DDTHH:MM:SS",
    "pomodoro_minutes": 25
  },
  "days": [
    {
      "date": "YYYY-MM-DD",
      "hidden": false,
      "comments": "string",
      "tasks": [
        {
          "id": "t-001",
          "title": "string",
          "description": "string",
          "comments": "string",
          "status": "pending | in_progress | done",
          "time_spent_minutes": 0
        }
      ]
    }
  ]
}
```

### 2.2. Regras de Edição
* **Nunca apague histórico:** Nunca remova dias passados, comentários escritos pelo usuário (tanto no dia quanto em `task.comments`) ou valores acumulados em `time_spent_minutes`.
* **Preserve IDs existentes e converta marcadores provisórios:** Ao mover uma tarefa de um dia para outro ou editar sua descrição/comentário, mantenha o mesmo `id`. Para novas tarefas — inclusive quando o diagnóstico do Tutor trouxer marcadores como `t-NOVO-1`, `t-NOVO-2` ou um `t-XXX` em conflito — gere sempre a próxima sequência numérica livre considerando todos os dias do plano (`t-002`, `t-003`, etc.).
* **Granularidade executável por padrão:** Ao criar ou reorganizar tarefas do dia, subdivida temas amplos em subtarefas menores, concretas e executáveis (~20 a 50 minutos cada, 1 a 2 Pomodoros), cada uma como sua própria tarefa `t-XXX` — **a menos que o usuário peça explicitamente tarefas maiores/macro**.
* **Respeite `hidden: true`:** Dias marcados como `hidden: true` são considerados encerrados/arquivados pelo usuário. Não reabra esses dias nem mova novas tarefas para eles. Só marque um dia passado como `hidden: true` quando todas as suas tarefas estiverem concluídas ou reagendadas e isso for solicitado.
* **Atualize o timestamp:** Sempre atualize `meta.last_updated` com a data e hora atuais (ISO 8601 `YYYY-MM-DDTHH:MM:SS`) ao salvar o arquivo.
* **Ordenação dos dias e preservação da ordem dentro do dia:**
  * Mantenha o array `days` sempre ordenado cronologicamente pela chave `date` (da mais antiga para a mais recente), sem datas duplicadas.
  * **Preserve a ordem das tarefas dentro de cada dia (`day.tasks`):** nunca reordene tarefas existentes dentro do mesmo dia (o usuário pode organizá-las manualmente pelos botões `↑` / `↓` ou por arrastar e soltar na interface), a menos que o usuário peça explicitamente para reordenar. Adicione novas tarefas ao final da lista do dia correspondente (ou na posição pedida).

---

## 3. Regras para `references_data.json` e `REFERENCIAS_E_METAS.md`

### 3.1. Localização e Esquema de `references_data.json`
No modo padrão (`data/plans.json` ativo), edite exclusivamente `data/plans/<plan_id>/references_data.json` e `data/plans/<plan_id>/REFERENCIAS_E_METAS.md` (use a raiz apenas no modo legado se `data/plans.json` não existir).

Use exatamente estas chaves (Pydantic `extra="forbid"`):
```json
{
  "papers": [
    {
      "id": "p-001",
      "title": "string",
      "status": "not_started | reading | read",
      "optional": false
    }
  ],
  "criteria": [
    {
      "id": "c-001",
      "title": "string",
      "done": false
    }
  ],
  "book_title": "string",
  "book_chapters": [
    {
      "id": "b-001",
      "title": "string",
      "done": false
    }
  ],
  "doubts": "string",
  "decision_question": "string",
  "decision_families": "string"
}
```

### 3.2. Regras de Edição de Referências
* Preserve IDs existentes (`p-NNN`, `c-NNN`, `b-NNN`) e gere novos IDs sequenciais ao adicionar papers, critérios ou capítulos.
* Ao atualizar `doubts`, `decision_question` ou `decision_families`, **acrescente ou refine sem apagar** anotações anteriores do usuário, salvo instrução explícita.
* Sempre que alterar `data/plans/<plan_id>/references_data.json`, atualize também `data/plans/<plan_id>/REFERENCIAS_E_METAS.md` refletindo exatamente o estado atual dos papers, critérios, leitura paralela e dúvidas.

---

## 4. Fonte Única de Verdade e Regra Anti-Mistura de Planos (`data/plans.json`)

* **Fonte Única de Verdade:** quando `data/plans.json` existir, cada plano vive **exclusivamente** em `data/plans/<plan_id>/` (`study_data.json`, `references_data.json`, `PROGRESSO_ESTUDOS.md`, `REFERENCIAS_E_METAS.md`). **Nunca espelhe arquivos na raiz** nem crie cópias duplicadas.
* **Regra Anti-Mistura de Planos (OBRIGATÓRIA antes de qualquer edição):**
  1. **Leia `data/plans.json` primeiro** para conhecer `active_plan_id` e todos os planos cadastrados (`id`, `name`, `subtitle`).
  2. **Identifique o `<plan_id>` exato:** dê prioridade ao carimbo `**Plano-alvo:** Nome do Plano (\`plan-XXX\`)` ou `- **Plano ativo:** Nome do Plano (\`plan-XXX\`)` quando vier no diagnóstico/contexto; caso não exista carimbo, compare o assunto do pedido com `name` e `subtitle` dos planos em `data/plans.json`.
  3. **Trava de Conflito ou Ambiguidade — PARE e pergunte:** se o assunto do diagnóstico/pedido **conflitar** com o plano ativo ou com o `Plano-alvo` informado, ou se não houver correspondência inequívoca em `data/plans.json`, **PARE imediatamente e pergunte ao usuário** em qual plano aplicar (ou se deseja criar um novo plano). **Nunca misture dois assuntos no mesmo plano nem sobrescreva outro plano.**
  4. **Edite exclusivamente `data/plans/<plan_id>/`:** não toque em pastas de outros planos (`data/plans/<outro_id>/`), nem em `data/.backups/` ou `data/ui_prefs.json`.
  5. **Sincronia de nome:** se alterar `meta.project_name` em `data/plans/<plan_id>/study_data.json`, atualize também o campo `name` correspondente em `data/plans.json`.

---

## 5. Regras para `PROGRESSO_ESTUDOS.md` (`data/plans/<plan_id>/PROGRESSO_ESTUDOS.md`)

Este arquivo será copiado pelo usuário (ou lido automaticamente via *Contexto da Sessão*) no início de cada sessão no NotebookLM/Tutor. Ele deve ser **objetivo, denso em informação e sem preenchimento genérico**.

Sempre sobrescreva `data/plans/<plan_id>/PROGRESSO_ESTUDOS.md` (ou `docs/PROGRESSO_ESTUDOS.md` apenas no modo legado sem `data/plans.json`) mantendo exatamente a estrutura abaixo:

```markdown
# Progresso de Estudos — [Nome do Projeto]
*Última atualização: YYYY-MM-DD*

## 1. Métricas Gerais
- **Tarefas concluídas:** X / Y (Z%)
- **Tempo total registrado:** Xh Ym
- **Dias ativos (não ocultos):** N

## 2. Tópicos Concluídos
- **[YYYY-MM-DD] Título da tarefa** (`Xm`) — Breve nota sobre o que foi dominado (com base nos comentários ou diagnóstico).

## 3. Pendências e Gargalos
- **[YYYY-MM-DD] Título da tarefa** (`status`, `Xm` gastos) — Motivo do atraso ou dificuldade relatada pelo usuário nos comentários/diagnóstico.

## 4. Dificuldades Recorrentes
- Liste padrões de trava identificados nos comentários recentes, nas notas de tarefa ou no último feedback do NotebookLM.

## 5. Foco Recomendado para a Próxima Sessão
- 2 a 4 pontos diretos indicando o que o NotebookLM deve priorizar ou cobrar do usuário hoje.
```

### Restrições do Relatório
* Calcule os totais de tempo e contagem de tarefas diretamente a partir de `data/plans/<plan_id>/study_data.json` (não estime valores).
* Se não houver dificuldades registradas, escreva apenas `Nenhuma dificuldade registrada até o momento.`
* Mantenha o texto conciso para não desperdiçar janela de contexto no Tutor.

---

## 6. Regras para `docs/CHANGELOG_IA.md`

Adicione uma nova entrada no **topo** de `docs/CHANGELOG_IA.md` (ordem cronológica inversa) sempre que alterar o cronograma ou referências. Cite sempre o nome e o ID do plano atualizado e use no máximo 3 linhas por atualização:

```markdown
## YYYY-MM-DD — Nome do Plano (plan-XXX)
- **Ação:** [Resumo objetivo das tarefas/referências criadas, movidas ou ajustadas].
- **Motivo:** [Baseado no diagnóstico do Tutor / comentários do usuário].
```

---

## 7. Fluxo de Execução Padrão

Quando o usuário fornecer um diagnóstico do Tutor ou pedir uma atualização do Folio, execute nesta ordem:

1. Leia `data/plans.json` (se existir) e aplique a **Regra Anti-Mistura de Planos** (Seção 4) para resolver o `<plan_id>` exato (parando para perguntar em caso de conflito ou ambiguidade). Em seguida, leia `data/plans/<plan_id>/study_data.json`, `data/plans/<plan_id>/references_data.json` (se existir) e as últimas 3 entradas de `docs/CHANGELOG_IA.md` (no modo legado sem `data/plans.json`, leia `data/study_data.json` e `data/references_data.json`).
2. Aplique as alterações solicitadas exclusivamente em `data/plans/<plan_id>/study_data.json` (Seção 2, preservando a ordem das tarefas dentro de cada dia, salvo pedido explícito) e, se aplicável, em `data/plans/<plan_id>/references_data.json` + `data/plans/<plan_id>/REFERENCIAS_E_METAS.md` (Seção 3).
3. Reescreva `data/plans/<plan_id>/PROGRESSO_ESTUDOS.md` (Seção 5).
4. Verifique que **nenhum arquivo espelho foi criado na raiz** (`data/study_data.json`, `data/references_data.json`, `docs/PROGRESSO_ESTUDOS.md`, `docs/REFERENCIAS_E_METAS.md`) quando `data/plans.json` existir.
5. Registre a mudança no topo de `docs/CHANGELOG_IA.md` citando o plano-alvo (Seção 6).
6. Valide que os arquivos JSON modificados em `data/plans/<plan_id>/` (e `data/plans.json`, se alterado) são sintaticamente válidos.
7. *(Opcional)* Se existir `.git` na pasta, execute o commit (Seção 8); caso contrário, finalize e apresente um resumo amigável em português do que foi atualizado no plano.

---

## 8. Regras de Git (Opcional — apenas se a pasta usar Git)

* **Ignore completamente esta seção** se a pasta do Folio não tiver um diretório `.git` (usuários do `Folio.exe` portátil não precisam de Git).
* Quando houver Git inicializado, faça stage apenas dos arquivos modificados pelo fluxo (`data/plans.json`, `data/plans/<plan_id>/`, `docs/CHANGELOG_IA.md` — ou os caminhos na raiz apenas se `data/plans.json` não existir). **Nunca** faça stage de `data/.backups/`, `data/ui_prefs.json` ou `.env`.
* Use o padrão de mensagem de commit:
  * Atualização de plano + relatório: `chore(plan): update schedule and progress md - YYYY-MM-DD`
  * Apenas atualização de relatório: `docs(progress): refresh study progress report - YYYY-MM-DD`
* **Proibido:** Nunca execute `git push --force`, `git reset --hard` ou `git clean -fd`.
