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
  <strong>Um tracker de estudos local-first, versionado em Git e com visual Liquid Glass, feito para operar em sintonia com o NotebookLM, Gemini e Google Antigravity.</strong>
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
- **Feito para estudar com IA:** gera com 1 clique o contexto perfeito para o **NotebookLM / Gemini / ChatGPT** e inclui um guia pronto que ensina a IA a devolver um plano estruturado para o **Google Antigravity** (ou qualquer agente de código) atualizar suas tarefas, datas e leituras automaticamente.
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
      <h3>📚 Múltiplos Planos de Estudos</h3>
      Separe matérias, pesquisas, idiomas ou concursos pelo seletor no topo. Cada plano mantém isolados seu cronograma, referências, metas e relatórios.
    </td>
    <td width="50%" valign="top">
      <h3>⏱ Pomodoro Circular + Modo Livre + Tempo Extra</h3>
      Foque em uma tarefa ou use o <strong>Modo Livre</strong>. Se entrar no ritmo e passar da meta em <code>00:00</code>, o timer avisa suavemente e continua contando <strong>tempo extra (<code>+MM:SS</code>)</strong>, somando tudo ao finalizar!
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🗂 Cronograma Diário + Notas (💬)</h3>
      Status em 1 clique, <strong>Drag-and-Drop</strong> entre dias, <strong>Empurrar pendências (Rollover)</strong>, arquivamento de dias encerrados e comentários por tarefa que vão junto para a IA.
    </td>
    <td width="50%" valign="top">
      <h3>🫧 Mapa de Densidade (Clusters)</h3>
      Visualização SVG em anéis de contorno (janela paginada de 5 dias) onde cada nó representa uma tarefa pelo tempo investido e status, com inspeção ao passar o mouse.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>📑 Aba Referências & Metas</h3>
      Gerencie leituras/papers (<code>Não iniciado → Lendo → Lido</code>), critérios de sucesso, leitura paralela, diário de dúvidas e notas estratégicas.
    </td>
    <td width="50%" valign="top">
      <h3>⚡ Sincronização Inteligente</h3>
      O app monitora mudanças feitas externamente (como o Antigravity editando seu plano) e exibe um banner <strong>"Atualização detectada — Atualizar agora"</strong> sem precisar reiniciar.
    </td>
  </tr>
</table>

---

## 🧠 Fluxo com IA (escolha a IA que você já usa)

O Folio funciona perfeitamente sozinho (modo manual), mas brilha de verdade quando conectado ao seu **Tutor de IA** (**NotebookLM**, **Gemini**, **Claude** ou **ChatGPT**) e ao seu **Agente Operador** preferido em **`⚙`** (**Google Antigravity**, **Claude Code**, **Cursor** ou **Codex**):

```mermaid
flowchart LR
    A["📖 Estudar no Folio<br/>Pomodoro (+MM:SS), notas 💬 e metas"] -->|"1. Contexto da Sessão"| B["🎓 Tutor de IA<br/>(NotebookLM / Gemini / Claude / ChatGPT)"]
    B -->|"2. Diagnóstico estruturado<br/>tarefas + referências + metas"| C["🤖 Agente escolhido em ⚙<br/>(Antigravity · Claude Code · Cursor · Codex)"]
    C -->|"3. Atualiza só data/ & docs/<br/>trava automática de design"| D[("💾 Plano Local<br/>data/ & docs/")]
    D -->|"4. Banner automático<br/>Atualizar agora"| A
```

- **Proteção automática para iniciantes:** o Folio já cria `AGENT_RULES.md`, `AGENTS.md`, `CLAUDE.md` e `.agents/rules/folio-operator.md` na sua pasta — assim o agente lê as regras sozinho ao abrir e fica **proibido de mexer no código ou design do app**.
- **Sem precisar de API paga:** todo o fluxo acima usa apenas sua conta normal das IAs.
- **API de Resumo opcional (em `⚙`):** se quiser o atalho de 1 clique **Atualizar Resumo (API)** no topo, basta salvar uma chave do **Google Gemini (nível gratuito)**, **Anthropic Claude** ou **OpenAI** em `⚙` (salva apenas localmente no seu computador; o botão fica oculto enquanto não houver chave configurada).

> 📖 Quer aprender passo a passo? Leia o **[Tutorial Completo (`docs/TUTORIAL.md`)](docs/TUTORIAL.md)** ou abra o botão **`?`** dentro do próprio Folio!

---

## 🚀 Como Começar

### Opção 1 — Windows 11 com 1 clique (`Folio.exe` portátil — Recomendado)

1. Baixe **`Folio.exe`** na página de [**Última Release**](https://github.com/oi-silva/folio/releases/latest).
2. Dê dois cliques em **`Folio.exe`** (não precisa instalar Python!).
3. Na primeira abertura, escolha onde deseja guardar seus planos (sugestão padrão: `Documentos\Folio`) — ele já cria o plano inicial com **tarefas-modelo interativas** ensinando a usar tudo na prática!

> **Nota sobre o Windows SmartScreen:** por ser um projeto open-source independente sem certificado pago da Microsoft, o Windows pode exibir *"O Windows protegeu o computador"* na 1ª execução. Basta clicar em **Mais informações → Executar assim mesmo** (ou compilar você mesmo a partir do código-fonte abaixo!).

<details>
<summary><strong>Opção 2 — Windows 11 via Instalador Visual (a partir do código-fonte)</strong></summary>

```bash
git clone https://github.com/oi-silva/folio.git
cd folio
```

Depois dê dois cliques em **`Instalar_Folio.bat`** — o instalador visual (Tkinter) cria o ambiente Python local, gera a logo `.ico` do Folio, instala os atalhos na Área de Trabalho / Menu Iniciar e inclui o **`Desinstalar_Folio.bat`** (com opção de backup dos seus planos).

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

Acesse **`http://127.0.0.1:8000`** no navegador.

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

---

## 🏗 Arquitetura & Stack

- **Backend:** Python 3.11+ · **FastAPI** · **Pydantic v2** (validação estrita `extra="forbid"`) · gravação atômica (`NamedTemporaryFile` + `fsync` + `os.replace`) · suporte opcional multi-provedor para resumo (`google-genai` + HTTP stdlib para Claude e OpenAI).
- **Frontend:** **HTML5, CSS3 e JavaScript puro** (zero frameworks pesados, zero etapa de build, carregamento instantâneo).
- **App Desktop:** **pywebview** sobre **Microsoft Edge WebView2** (nativo do Windows 11) + Win32 `dwmapi` para barra de título dinâmica + gerador puro-Python de `.ico`.
- **Testes:** `pytest` + FastAPI `TestClient` (24 testes automatizados cobrindo CRUD atômico, múltiplos planos, sincronia de nome, preferências em disco, lançador de agentes, API multi-provedor mascarada e `.ico`).

```bash
pytest -v
```

---

## 🗺 Roadmap

- [x] Cronograma diário com Drag-and-Drop, Rollover, arquivamento e notas por tarefa (`💬`)
- [x] Pomodoro circular com Modo Livre, alerta sonoro Web Audio e pausa curta
- [x] Mapa de Densidade (Cluster Explorer) paginado + aba **Referências & Metas**
- [x] Visual Liquid Glass com 4 paletas Claro/Escuro + barra de título nativa Windows 11
- [x] Múltiplos planos de estudos + detecção automática de alterações externas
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
