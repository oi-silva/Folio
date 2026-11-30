# Contribuindo com o Folio

Obrigado pelo interesse em contribuir com o **Folio**! Toda melhoria — desde correções de bugs e novas paletas até suporte a idiomas (`PT-BR` / `EN`) e melhorias de acessibilidade — é muito bem-vinda.

## Como configurar o ambiente local

1. Faça um **fork** do repositório e clone localmente:
   ```bash
   git clone https://github.com/<seu-usuario>/folio.git
   cd folio
   ```
2. Crie e ative um ambiente virtual Python 3.11+:
   ```bash
   python -m venv .venv
   # Linux / macOS:
   source .venv/bin/activate
   # Windows (PowerShell/CMD):
   .venv\Scripts\activate
   ```
3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
4. Rode a suíte de testes para confirmar que tudo passa:
   ```bash
   pytest -v
   ```
5. Inicie o servidor local de desenvolvimento:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

## Padrões do projeto

- **Privacidade & Local-First:** nunca faça commit de arquivos `.env`, chaves de API ou dados pessoais de estudo. O repositório deve manter apenas o conjunto inicial genérico em `data/`.
- **Comentários de código em inglês:** mantenha comentários técnicos e docstrings em inglês para facilitar contribuições internacionais. A interface e a documentação inicial estão em português (`PT-BR`), com internacionalização (`PT-BR` / `EN`) planejada no roadmap.
- **Arquitetura leve:** priorize HTML/CSS/JS puro no frontend (sem build step obrigatório) e escrita atômica no backend (`atomic_write_text` / `atomic_write_json`).
- **Testes:** toda nova rota ou regra de negócio no backend deve vir acompanhada de testes em `tests/test_api.py`.

## Fluxo de Pull Request

1. Crie uma branch descritiva a partir de `main` (`feat/i18n-en`, `fix/pomodoro-reset`, `docs/tutorial-en`).
2. Rode `pytest -v` antes de abrir o PR.
3. Preencha o template de Pull Request explicando o motivo da mudança e, se houver alteração visual, anexe capturas de tela nos modos **Claro** e **Escuro**.

## Internacionalização (Em breve)

Temos planos de oferecer suporte nativo a **Português (`PT-BR`)** e **English (`EN`)** na interface e um `README.en.md`. Se quiser ajudar com a camada de tradução, abra uma *Issue* ou *Discussion* para alinharmos a estrutura de chaves antes de implementar!
