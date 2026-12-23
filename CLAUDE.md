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

- Dashboard: http://127.0.0.1:8000/
- API: http://127.0.0.1:8000
- Documentação interativa: http://127.0.0.1:8000/docs
- Health check: `GET /health` → `{"status": "ok"}`
- Testes: `pytest` (detalhes em [Testes](#testes))

## Estrutura de pastas

```
app/
  __init__.py
  __main__.py      # `python -m app`: sobe o Uvicorn lendo HOST e PORT do ambiente
  main.py          # instância FastAPI, lifespan (cria o banco), /health
  database.py      # caminho do SQLite, get_connection(), init_db()
  exportacao.py    # geração do CSV (módulo csv)
  static/          # dashboard.html
  errors.py        # handler de validação → 422 {"erro": "..."}
  models/          # modelos Pydantic (entrada/saída da API): transacao, categoria, resumo
  repositories/    # acesso a dados (SQL com sqlite3): transacoes, categorias, resumo
  routers/         # routers FastAPI: /transacoes, /categorias, /saldo e /resumo, /export.csv, / (dashboard)
data/              # arquivo do banco (gastos.db), fora do git
tests/             # testes pytest
specs/             # specs das funcionalidades (fonte da verdade)
docs/              # material de apoio
requirements.txt
Dockerfile         # imagem de deploy (.dockerignore só deixa entrar app/ e requirements.txt)
.env.example       # modelo das variáveis de ambiente (.env fica fora do git)
```

## Testes

Com o ambiente virtual ativo, na raiz do projeto:

```bash
python -m pytest                          # suíte completa
python -m pytest tests/test_filtros.py    # um arquivo
python -m pytest -k resumo                # só testes com "resumo" no nome
```

```
tests/
  conftest.py          # fixture automática: banco temporário por teste (GASTOS_DB_PATH)
  test_transacoes.py   # criar, listar, editar, excluir, validação (422) e 404
  test_categorias.py   # categorias, associação à transação, filtro por categoria, migração
  test_resumo.py       # /saldo e /resumo: totais, quebra por categoria, mês vazio ou inválido
  test_filtros.py      # filtros de /transacoes: combinados, isolados, limites e erros
  test_exportacao.py   # /export.csv: colunas, filtros, textos especiais e erros
  test_dashboard.py    # / serve a página e usa os endpoints existentes
  test_config.py       # HOST e PORT do ambiente
```

- Os testes chamam a API pelo `TestClient` do FastAPI, usado com `with` para rodar o lifespan (`init_db()`). Nunca usam `data/gastos.db`.
- Cada spec nova ganha os próprios testes; a suíte inteira deve passar antes de cada commit.

## Deploy

Toda a configuração vem de variáveis de ambiente (modelo em `.env.example`; o app não lê `.env` sozinho):

| Variável | Padrão local | No contêiner | Para quê |
|---|---|---|---|
| `PORT` | `8000` | `8000` | porta; valor inválido encerra o app com mensagem |
| `HOST` | `127.0.0.1` | `0.0.0.0` | endereço em que o app escuta |
| `GASTOS_DB_PATH` | `data/gastos.db` | `/data/gastos.db` | arquivo do SQLite |

```bash
docker build -t gastos .
docker run -d --name gastos -e PORT=8080 -p 127.0.0.1:8080:8080 -v gastos-dados:/data gastos
```

Numa hospedagem com contêiner:

1. Enviar o código ao GitHub e criar o serviço a partir do repositório (ela usa o `Dockerfile`).
2. Montar um disco persistente em `/data`.
3. Configurar as variáveis no painel: `PORT`, se a hospedagem não a definir sozinha. `HOST` e `GASTOS_DB_PATH` já vêm certos na imagem.
4. Usar `/health` como verificação de saúde, com uma única instância.
5. Restringir o acesso antes de cadastrar dados reais.
6. Conferir `/health`, `/` e `/export.csv` na URL pública; cadastrar uma transação, publicar de novo e ver se ela continua lá.

- **Disco persistente em `/data` é obrigatório**: sem ele, os dados somem a cada nova publicação. O contêiner roda com o usuário de uid 1000, que precisa poder gravar ali.
- **Uma instância só**: o SQLite é um arquivo local.
- **Sem autenticação** (fora do escopo da spec): quem tiver a URL vê, altera e apaga tudo. Não publicar com dados reais sem uma proteção na frente (ex.: acesso restrito da hospedagem).
- Nenhuma credencial no código; o app hoje não usa nenhuma.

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
- **Validação**: centralizada nos schemas Pydantic (`TransacaoEntrada`, usado por POST e PUT). Regras: `valor` > 0 (após arredondar para 2 casas) e no máximo `999999999.99` (checado antes de arredondar; evita estourar o inteiro do SQLite), `tipo` em `entrada`/`saida`, `data` exatamente `YYYY-MM-DD` e válida (timestamps e datetimes são recusados), `descricao` não vazia (espaços nas pontas são removidos).
- **Mensagens de erro**: em português, legíveis, citando o campo (ex.: `valor deve ser maior que zero`). Vários erros numa requisição são juntados com `"; "`. Erros genéricos do Pydantic (campo ausente, tipo errado, JSON inválido) são traduzidos em `app/errors.py`, assim como rota inexistente (404), método não permitido (405) e corpo ilegível (400).
- **404 e demais erros HTTP**: mesmo formato `{ "erro": "<mensagem>" }` (handler de `HTTPException` em `app/errors.py`). Transação inexistente: `Transação não encontrada`.
- **PUT**: substituição completa; todos os campos são obrigatórios. **DELETE**: 204 sem corpo.
- **Sem `GET /transacoes/{id}`**: não faz parte do contrato; "buscar depois retorna 404" é verificado por PUT/DELETE no id removido.
- **Categoria na transação (aula 3)**: `categoria_id` é **opcional** (pode ser `null`). Motivo: a spec exige compatibilidade com transações antigas sem categoria; torná-la obrigatória deixaria o banco com registros que a API não aceitaria (e quebraria PUT em transações antigas). Nos resumos, transações sem categoria entram como "sem categoria".
- **`categoria_id` inexistente** no POST/PUT de transação: HTTP 422 `{ "erro": "categoria_id não existe" }`.
- **Ids que não cabem no inteiro do SQLite**: tratados como inexistentes (`id_possivel()` em `app/database.py`), com a mesma resposta 404/422/`[]` de qualquer id inexistente. Com milhares de dígitos, são recusados antes, como número ou corpo inválido (422/400).
- **Filtro por categoria inexistente** (`GET /transacoes?categoria=...`): retorna **200 com lista vazia** `[]`, nunca 404. Motivo: 404 é para recurso de caminho inexistente; o filtro só restringe uma coleção que existe, e assim fica consistente com os filtros combinados da aula 5 e com o "sem resultados → vazio/zeros" da aula 4.
- **Valor do filtro `categoria`**: se for só dígitos, é tratado como `id`; caso contrário, como `nome`.
- **Nomes de categoria**: comparação sem diferenciar maiúsculas/minúsculas, tanto no filtro quanto na unicidade (`Alimentacao` e `alimentacao` são o mesmo nome → duplicado retorna 422).
- **PUT e categoria**: como o PUT é substituição completa, omitir `categoria_id` remove a categoria da transação (`null`).
- **Unicidade de nome**: coluna `categorias.nome_chave` (`nome.strip().casefold()`) com `UNIQUE`; não usamos `COLLATE NOCASE` porque ele só ignora maiúsculas em ASCII (falharia com `ALIMENTAÇÃO`). Acentos **não** são ignorados (`alimentacao` ≠ `alimentação`).
- **Filtro vazio**: parâmetro vazio (ex.: `?categoria=`, `?data_inicio=`) equivale a não filtrar.
- **Filtros de `GET /transacoes` (aula 5)**: `categoria`, `data_inicio`, `data_fim`, `valor_min`, `valor_max`; opcionais, combinados por E, com limites **inclusivos**. Validados em `FiltrosTransacao` (`app/models/transacao.py`); o repositório junta condições SQL fixas com parâmetros `?`.
- **Filtros inválidos → 422**: data fora de `YYYY-MM-DD`, valor não numérico ou negativo (zero é aceito), período invertido (`data_inicio não pode ser maior que data_fim`) ou faixa invertida (`valor_min não pode ser maior que valor_max`).
- **Casas extras em `valor_min`/`valor_max`**: não usam `ROUND_HALF_UP`; o mínimo sobe e o máximo desce para o centavo (`valor_min=10.001` não traz 10.00).
- **Chave estrangeira**: `get_connection()` liga `PRAGMA foreign_keys = ON` (o SQLite vem com isso desligado).
- **Migrações**: feitas em `init_db()` de forma idempotente (ex.: `ALTER TABLE ... ADD COLUMN` só se a coluna não existir, checado via `PRAGMA table_info`). Nunca apagar/recriar tabelas com dados.
- **Agregações (aula 4)**: somas feitas em SQL sobre `valor_centavos` (inteiros); convertidas para `Decimal` só na leitura. Sem transações → zeros.
- **`por_categoria` no resumo**: soma **só saídas** (a spec pede "quebra de gastos") e traz apenas categorias com gasto no mês. Ordem: `total` decrescente; empate por nome. Saídas sem categoria entram como `"sem categoria"`; o agrupamento é por `categoria_id`, não por nome.
- **Contrato de `GET /saldo`**: `{ entradas, saidas, saldo }`, somando todas as transações.
- **Contrato de `GET /resumo?mes=YYYY-MM`**: `{ mes, entradas, saidas, saldo, por_categoria: [{ categoria, total }] }`. `mes` repete o valor pedido, `categoria` é o nome (texto) e `saldo` = `entradas` - `saidas` (pode ser negativo). Ex.: `{"mes": "2026-08", "entradas": 5000.0, "saidas": 123.4, "saldo": 4876.6, "por_categoria": [{"categoria": "alimentacao", "total": 123.4}]}`. Mês sem transações: 200 com zeros e `por_categoria: []`.
- **Parâmetro `mes`**: obrigatório, exatamente `YYYY-MM` e mês válido (tipo `Mes` em `app/models/resumo.py`); caso contrário, 422.
- **`GET /export.csv` (aula 6)**: mesmos filtros, validação e ordem de `GET /transacoes`. Colunas `id,data,descricao,valor,tipo,categoria_id,categoria`; `valor` com 2 casas e ponto (`123.40`); sem categoria → campos vazios; sem resultados → só o cabeçalho. Separador vírgula, UTF-8 com BOM (acentos no Excel).
- **Textos no CSV saem como gravados**: uma descrição iniciada por `=` pode ser lida como fórmula por planilhas.
- **Dashboard (`GET /`)**: HTML estático que consome `/saldo` e `/resumo`; o gráfico é do mês escolhido (padrão: mês atual). Chart.js por CDN com versão fixa e `integrity`: ao trocar a versão, recalcular o hash. Dados da API entram na página como texto (`textContent`), nunca como HTML.
- **Banco nos testes**: a variável de ambiente `GASTOS_DB_PATH` sobrescreve o caminho do banco; `tests/conftest.py` usa um arquivo temporário por teste.

## Fluxo de trabalho (SDD)

1. Ler a spec em `specs/`.
2. Propor o plano e esperar aprovação antes de mexer em arquivos.
3. Implementar **apenas** o que a spec pede.
4. Verificar cada item dos "Critérios de aceite" da spec.
5. Registrar aqui qualquer decisão nova que surgir.
