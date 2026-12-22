# Controle de Gastos Pessoais — API

API REST para registrar e consultar as entradas e saídas de dinheiro de uma pessoa.
O projeto segue SDD (Spec-Driven Development): cada funcionalidade nasce de uma spec em `specs/`.

## Stack

- Python 3.11+
- FastAPI
- SQLite, acessado com o módulo `sqlite3` da biblioteca padrão (sem ORM)
- Pydantic v2
- pytest + httpx para testes

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Documentação interativa: http://127.0.0.1:8000/docs
- Health check: `GET /health` → `{"status": "ok"}`
- Testes: `pytest`

## Estrutura de pastas

```
app/
  __init__.py
  main.py          # instância FastAPI, lifespan (cria o banco), /health
  database.py      # caminho do SQLite, get_connection(), init_db()
  errors.py        # handler de validação → 422 {"erro": "..."}
  models/          # modelos Pydantic (entrada/saída da API)
  repositories/    # acesso a dados (SQL com sqlite3), um módulo por recurso
  routers/         # routers FastAPI, um por recurso
data/              # arquivo do banco (gastos.db), fora do git
tests/             # testes pytest
specs/             # specs das funcionalidades (fonte da verdade)
docs/              # material de apoio
requirements.txt
```

## Convenções

- **Datas**: sempre ISO `YYYY-MM-DD`.
- **Valores monetários**: `Decimal` (nunca `float`), sempre com 2 casas decimais.
- **Tipo de transação**: sempre `"entrada"` ou `"saida"` (minúsculo, sem acento).
- **Erros de validação**: HTTP 422 com corpo `{ "erro": "<mensagem>" }`, tratados em `app/errors.py`.
- **Banco**: SQLite em arquivo local (`data/gastos.db`), criado na inicialização se não existir (`init_db()` no lifespan). Cada spec adiciona as próprias tabelas em `init_db()`.
- **Acesso a dados**: SQL escrito à mão com `sqlite3` e parâmetros `?` (nunca concatenar strings em SQL). Escolhido em vez de SQLModel (restrição da spec da aula 1).
- **Valor no banco**: guardado como inteiro em centavos (`valor_centavos`); convertido para `Decimal` com 2 casas na leitura.
- **Valor no JSON**: sai como número (ex.: `123.4`, `5000.0`); o zero final pode sumir, mas o valor tem sempre no máximo 2 casas. Entrada com mais casas é arredondada (`ROUND_HALF_UP`).
- **Ordenação de listagens**: `data` decrescente; empate por `id` decrescente (último registrado primeiro).
- **Validação**: centralizada nos schemas Pydantic (`TransacaoEntrada`, usado por POST e PUT). Regras: `valor` > 0 (após arredondar para 2 casas), `tipo` em `entrada`/`saida`, `data` exatamente `YYYY-MM-DD` e válida (timestamps e datetimes são recusados), `descricao` não vazia (espaços nas pontas são removidos).
- **Mensagens de erro**: em português, legíveis, citando o campo (ex.: `valor deve ser maior que zero`). Vários erros numa requisição são juntados com `"; "`. Erros genéricos do Pydantic (campo ausente, tipo errado, JSON inválido) são traduzidos em `app/errors.py`.
- **404 e demais erros HTTP**: mesmo formato `{ "erro": "<mensagem>" }` (handler de `HTTPException` em `app/errors.py`). Transação inexistente: `Transação não encontrada`.
- **PUT**: substituição completa; todos os campos são obrigatórios. **DELETE**: 204 sem corpo.
- **Sem `GET /transacoes/{id}`**: não faz parte do contrato; "buscar depois retorna 404" é verificado por PUT/DELETE no id removido.
- **Banco nos testes**: a variável de ambiente `GASTOS_DB_PATH` sobrescreve o caminho do banco; `tests/conftest.py` usa um arquivo temporário por teste.

## Fluxo de trabalho (SDD)

1. Ler a spec em `specs/`.
2. Propor o plano e esperar aprovação antes de mexer em arquivos.
3. Implementar **apenas** o que a spec pede.
4. Verificar cada item dos "Critérios de aceite" da spec.
5. Registrar aqui qualquer decisão nova que surgir.
