# Política de Segurança

## Modelo de Privacidade do Folio

O **Folio** foi desenhado como uma aplicação **100% local-first**:

- Todos os planos, tarefas, comentários e referências ficam armazenados exclusivamente em arquivos locais (`data/` e `docs/`).
- O servidor FastAPI escuta apenas em `127.0.0.1` (loopback local) por padrão.
- As chaves de API de resumo opcional (Gemini, Claude ou OpenAI) são salvas apenas no arquivo `.env` local (ignorado pelo `.gitignore`) e nunca são retornadas em texto claro pela API (`/api/settings/api-key` retorna apenas o status e os últimos 4 caracteres mascarados).

## Versões Suportadas

| Versão | Suporte de Segurança |
| :--- | :--- |
| `1.x` (mais recente) | :white_check_mark: Suportada |

## Como Reportar uma Vulnerabilidade

Por favor, **não** abra uma *Issue* pública para vulnerabilidades de segurança (como execução arbitrária de código, traversal de caminhos ou vazamento de credenciais).

Em vez disso:

1. Utilize a aba **Security → Advisories → Report a vulnerability** diretamente neste repositório no GitHub (`oi-silva/folio`).
2. Inclua os passos para reproduzir, o impacto esperado e, se possível, uma sugestão de correção.

Responderemos o mais rápido possível para confirmar o recebimento e coordenar a correção antes da divulgação pública.
