<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg" />
  <img src="assets/banner-light.svg" alt="Folio — Plano de Estudos integrado ao NotebookLM" width="100%" />
</picture>

<br />

<p>
  <strong>🇧🇷 Português</strong> &nbsp;·&nbsp; <em>🇺🇸 English (em breve)</em>
</p>

<p>
  <a href="https://github.com/oi-silva/folio/releases/latest">
    <img src="https://img.shields.io/github/v/release/oi-silva/folio?label=Download&color=e34b22&style=for-the-badge" alt="Última Release" />
  </a>
  <a href="https://github.com/oi-silva/folio/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/oi-silva/folio/ci.yml?branch=main&label=Testes&color=73e84c&style=for-the-badge" alt="Status CI" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-230b04?style=for-the-badge&logo=python&logoColor=cdef7f" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Windows_11-App_Nativo-230b04?style=for-the-badge&logo=windows11&logoColor=fdf1ee" alt="Windows 11 App Nativo" />
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/Licen%C3%A7a-MIT-cdef7f?style=for-the-badge&labelColor=230b04" alt="Licença MIT" />
  </a>
</p>

<p align="center">
  <strong>Um tracker de estudos local-first com visual Liquid Glass, feito para estudar no seu ritmo ou em sintonia com Tutores de IA (NotebookLM, Gemini, Claude, ChatGPT) e Agentes Operadores.</strong>
</p>

<p align="center">
  <a href="https://github.com/oi-silva/folio/releases/latest"><strong>⬇ Baixar Folio.exe (Windows 11)</strong></a>
  &nbsp;&nbsp;•&nbsp;&nbsp;
  <a href="#-como-começar">Como Começar</a>
  &nbsp;&nbsp;•&nbsp;&nbsp;
  <a href="#-fluxo-com-ia">Fluxo com IA</a>
  &nbsp;&nbsp;•&nbsp;&nbsp;
  <a href="docs/TUTORIAL.md">Tutorial Completo</a>
  &nbsp;&nbsp;•&nbsp;&nbsp;
  <a href="#-roadmap">Roadmap</a>
</p>

</div>

---

## ✨ Por que o Folio?

A maioria dos apps de estudo prende seus dados na nuvem ou obriga você a copiar e colar tudo manualmente quando estuda com IA. O **Folio** segue o caminho oposto:

- **100% local e seu:** todos os dados ficam em arquivos **JSON e Markdown** limpos no seu computador (zero conta obrigatória, zero assinatura, zero peso quando fechado — encerra o servidor local assim que você fecha a janela no `X`).
- **Feito para estudar com IA:** gera com 1 clique o contexto perfeito (com carimbo do plano ativo) para o **NotebookLM / Gemini / Claude / ChatGPT** e inclui um guia pronto que ensina a IA a devolver um plano estruturado para o seu agente favorito (**Google Antigravity**, **Claude Code**, **Cursor** ou **Codex**) atualizar suas tarefas, datas e leituras automaticamente.
- **Zero fricção visual:** interface *Liquid Glass* responsiva, **4 paletas orgânicas** com Modo Claro/Escuro (incluindo a barra superior nativa do Windows 11!), micro-interações ancoradas ao cursor e zero etapa de build no frontend.

---

## 🎨 4 Paletas Orgânicas (Claro & Escuro)

<p align="center">
  <img src="assets/palettes-showcase.svg" alt="4 Paletas Orgânicas do Folio: Terracota, Carmin, Botânico e Cítrico" width="100%" />
</p>

> No **Windows 11**, ao trocar de paleta ou alternar entre Modo Claro e Escuro na engrenagem **`⚙`**, até a **barra de título nativa da janela** e as barras de rolagem mudam de cor ao vivo!

<!--
### Prévia Real do App (descomente após adicionar preview-light.png e preview-dark.png em assets/)
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/preview-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="assets/preview-light.png" />
  <img src="assets/preview-light.png" alt="Interface do Folio" width="100%" />
</picture>
-->

---

## 🧩 O que vem pronto

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>📚 Múltiplos Planos Isolados</h3>
      Separe matérias, pesquisas, idiomas ou concursos pelo seletor no topo. Cada plano vive isolado em <code>data/plans/&lt;plan_id&gt;/</code> com backups rotativos em <code>data/.backups/</code> e carimbo <code>Plano-alvo</code> para evitar misturas.
    </td>
    <td width="50%" valign="top">
      <h3>⏱ Pomodoro Circular + Modo Livre + Tempo Extra</h3>
      Foque em uma tarefa ou use o <strong>Modo Livre</strong>. Se entrar no ritmo e passar da meta em <code>00:00</code>, o timer avisa suavemente e continua contando <strong>tempo extra (<code>+MM:SS</code>)</strong>, somando tudo ao finalizar!
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🗂 Cronograma Diário + Reordenação + Desfazer (↩)</h3>
      Status em 1 clique, reordenação no mesmo dia (<strong><code>↑</code> / <code>↓</code></strong> e <strong>arrastar e soltar</strong>), <strong>Desfazer/Refazer</strong> (<code>Ctrl+Z</code> / <code>Ctrl+Y</code>) para qualquer edição, <strong>Empurrar pendências</strong>, arquivamento e notas por tarefa (<code>💬</code>).
    </td>
    <td width="50%" valign="top">
      <h3>🫧 Mapa de Densidade (Clusters)</h3>
      Visualização SVG em anéis de contorno (janela paginada de 5 dias) onde cada nó representa uma tarefa pelo tempo investido e status, com inspeção ao passar o mouse.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>📑 Aba Referências & Metas</h3>
      Gerencie leituras/papers (<code>Não iniciado → Lendo → Lido</code>), critérios de sucesso, leitura paralela, diário de dúvidas e notas estratégicas — tudo salvo dentro do plano ativo.
    </td>
    <td width="50%" valign="top">
      <h3>⚡ Sincronização Inteligente</h3>
      O app monitora mudanças feitas externamente (como o agente editando seu plano) e exibe um banner <strong>"Atualização detectada — Atualizar agora"</strong> sem precisar reiniciar.
    </td>
  </tr>
</table>

---

## 🧠 Fluxo com IA (escolha a IA que você já usa)

O Folio funciona perfeitamente sozinho (modo manual), mas brilha de verdade quando conectado ao seu **Tutor de IA** (**NotebookLM**, **Gemini**, **Claude** ou **ChatGPT**) e ao seu **Agente Operador** preferido em **`⚙`** (**Google Antigravity**, **Claude Code**, **Cursor** ou **Codex**):

```mermaid
flowchart LR
    A["📖 Estudar no Folio<br/>Pomodoro (+MM:SS), notas 💬 e metas"] -->|"1. Contexto da Sessão (Plano ativo)"| B["🎓 Tutor de IA<br/>(NotebookLM / Gemini / Claude / ChatGPT)"]
    B -->|"2. Diagnóstico estruturado<br/>com Plano-alvo"| C["🤖 Agente escolhido em ⚙<br/>(Antigravity · Claude Code · Cursor · Codex)"]
    C -->|"3. Atualiza só data/plans/<plan_id>/<br/>(+ backup em data/.backups/)"| D[("💾 Plano Isolado<br/>data/plans/<plan_id>/")]
    D -->|"4. Banner automático<br/>Atualizar agora"| A
```

- **Proteção automática para iniciantes:** o Folio já cria `AGENT_RULES.md`, `AGENTS.md`, `CLAUDE.md` e `.agents/rules/folio-operator.md` na sua pasta — assim o agente lê as regras sozinho ao abrir, aplica a trava anti-mistura de planos e fica **proibido de mexer no código, no design do app ou em `data/.backups/`**.
- **Sem precisar de API paga:** todo o fluxo acima usa apenas sua conta normal das IAs.
- **API de Resumo opcional (em `⚙`):** se quiser o atalho de 1 clique **Atualizar Resumo (API)** no topo, basta salvar uma chave do **Google Gemini (nível gratuito)**, **Anthropic Claude** ou **OpenAI** em `⚙` (salva apenas localmente no seu computador; o botão fica oculto enquanto não houver chave configurada).

> 📖 Quer aprender passo a passo? Leia o **[Tutorial Completo (`docs/TUTORIAL.md`)](docs/TUTORIAL.md)** ou abra o botão **`?`** dentro do próprio Folio!

---

## 🚀 Como Começar

### Opção 1 — Windows 11 com 1 clique (`Folio.exe` portátil — Recomendado)

1. Baixe **`Folio.exe`** na página de [**Última Release**](https://github.com/oi-silva/folio/releases/latest).
2. Dê dois cliques em **`Folio.exe`** (não precisa instalar Python nem Git!).
3. Na primeira abertura, escolha onde deseja guardar seus planos (sugestão padrão: `Documentos\Folio`) — ele já cria o plano inicial com **tarefas-modelo interativas** ensinando a usar tudo na prática!

> **Nota sobre o Windows SmartScreen:** por ser um projeto open-source independente sem certificado pago da Microsoft, o Windows pode exibir *"O Windows protegeu o computador"* na 1ª execução. Basta clicar em **Mais informações → Executar assim mesmo** (ou compilar você mesmo a partir do código-fonte abaixo!).

<details>
<summary><strong>Opção 2 — Windows 11 via Instalador Visual (a partir do código-fonte)</strong></summary>

```bash
git clone https://github.com/oi-silva/folio.git
cd folio
```

Depois dê dois cliques em **`Instalar_Folio.bat`** — o instalador visual (Tkinter) cria o ambiente Python local, gera a logo `.ico` do Folio, inicializa o plano-modelo em `data/plans/plan-001/`, instala os atalhos na Área de Trabalho / Menu Iniciar e inclui o **`Desinstalar_Folio.bat`** (com opção de backup dos seus planos).

</details>

<details>
<summary><strong>Opção 3 — Linux, macOS ou Modo Desenvolvimento (Python + FastAPI)</strong></summary>

```bash
git clone https://github.com/oi-silva/folio.git
cd folio

python3 -m venv .venv
source .venv/bin/activate   # No Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Acesse **`http://127.0.0.1:8000`** no navegador. *(Ao iniciar pela primeira vez dentro de um clone novo, o servidor migra os arquivos-modelo iniciais da raiz para `data/plans/plan-001/` automaticamente.)*

Para rodar o modo janela desktop (`pywebview`) diretamente:
```bash
pip install -r requirements-desktop.txt
python -m app.desktop
```

Para compilar o seu próprio `Folio.exe` no Windows:
```powershell
python scripts/build_exe.py
```

</details>

### 💾 Backup Simples dos Seus Planos
- **Backups automáticos integrados (`data/.backups/`):** o Folio salva automaticamente até **5 snapshots rotativos por plano** antes de gravações ou exclusões.
- **Cópia de pasta (sem Git):** para fazer backup na nuvem ou em outro dispositivo, basta copiar a pasta **`Documentos\Folio`** (ou a subpasta **`data/`**) para o OneDrive, Google Drive ou pendrive. *(Opcionalmente, usuários familiarizados com Git podem manter um repositório privado no GitHub.)*

---

## 🏗 Arquitetura & Stack

- **Backend:** Python 3.11+ · **FastAPI** · **Pydantic v2** (validação estrita `extra="forbid"`) · gravação atômica (`NamedTemporaryFile` + `fsync` + `os.replace`) · isolamento multi-plano (`data/plans/<plan_id>/`) + backups rotativos (`data/.backups/`) · suporte opcional multi-provedor para resumo (`google-genai` + HTTP stdlib para Claude e OpenAI).
- **Frontend:** **HTML5, CSS3 e JavaScript puro** (zero frameworks pesados, zero etapa de build, carregamento instantâneo).
- **App Desktop:** **pywebview** sobre **Microsoft Edge WebView2** (nativo do Windows 11) + Win32 `dwmapi` para barra de título dinâmica + gerador puro-Python de `.ico`.
- **Testes:** `pytest` + FastAPI `TestClient` cobrindo CRUD atômico, isolamento multi-plano e migração legada, ordenação de tarefas no mesmo dia, Pomodoro `+MM:SS`, preferências em disco, lançador de agentes, API multi-provedor mascarada, geração do `.ico` e empacotamento/instalador Windows.

```bash
pytest -v
```

---

## 🗺 Roadmap

- [x] Cronograma diário com reordenação no mesmo dia (`↑` / `↓` + arrastar e soltar), Drag-and-Drop entre dias, Rollover, arquivamento e notas por tarefa (`💬`)
- [x] Pomodoro circular com Modo Livre, tempo extra (`+MM:SS`), alerta sonoro Web Audio e pausa curta
- [x] Mapa de Densidade (Cluster Explorer) paginado + aba **Referências & Metas**
- [x] Visual Liquid Glass com 4 paletas Claro/Escuro + barra de título nativa Windows 11
- [x] Múltiplos planos isolados (`data/plans/<plan_id>/`) + backups automáticos (`data/.backups/`) + detecção de alterações externas
- [x] Executável portátil `Folio.exe` + instalador/desinstalador visual
- [ ] **Internacionalização no app (`PT-BR` e `EN`)** — seletor de idioma na engrenagem `⚙`
- [ ] **Documentação em Inglês (`README.en.md` e tutorial em inglês)**
- [ ] Empacotamento nativo para macOS (`.app`) e Linux (`AppImage`)
- [ ] Exportação de estatísticas mensais e histórico visual de sessões Pomodoro

---

## 🤝 Contribuindo

Contribuições, ideias de temas, traduções e relatórios de bugs são super bem-vindos!

- Veja o guia em [CONTRIBUTING.md](CONTRIBUTING.md).
- Abra uma [Issue](https://github.com/oi-silva/folio/issues) para relatar bugs ou sugerir melhorias.
- Para questões de segurança ou privacidade, consulte [SECURITY.md](SECURITY.md).

---

## 📄 Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](LICENSE) para mais detalhes.

<div align="center">
  <br />
  <sub>Feito por <a href="https://github.com/oi-silva"><strong>Israel da Silva Oliveira (@oi-silva)</strong></a></sub>
</div>
