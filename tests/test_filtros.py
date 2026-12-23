import pytest
from fastapi.testclient import TestClient

from app.database import DEFAULT_DB_PATH, db_path
from app.main import app


@pytest.fixture
def c():
    with TestClient(app) as cliente:
        yield cliente


@pytest.fixture
def cenario(c):
    """`alvo1` e `alvo2` satisfazem COMBINADO; cada uma das outras falha em uma só condição."""
    ids = {
        nome: c.post("/categorias", json={"nome": nome}).json()["id"]
        for nome in ("alimentacao", "transporte")
    }
    for descricao, data, valor, categoria in [
        ("alvo1", "2026-08-01", 50, "alimentacao"),
        ("alvo2", "2026-08-31", 100, "alimentacao"),
        ("outra categoria", "2026-08-15", 75, "transporte"),
        ("sem categoria", "2026-08-16", 75, None),
        ("antes", "2026-07-31", 75, "alimentacao"),
        ("depois", "2026-09-01", 75, "alimentacao"),
        ("barata", "2026-08-17", 49.99, "alimentacao"),
        ("cara", "2026-08-18", 100.01, "alimentacao"),
    ]:
        r = c.post(
            "/transacoes",
            json={
                "data": data,
                "descricao": descricao,
                "valor": valor,
                "tipo": "saida",
                "categoria_id": ids.get(categoria),
            },
        )
        assert r.status_code == 201
    return ids


COMBINADO = {
    "categoria": "alimentacao",
    "data_inicio": "2026-08-01",
    "data_fim": "2026-08-31",
    "valor_min": "50",
    "valor_max": "100",
}


def filtrar(c: TestClient, **params) -> list[str]:
    r = c.get("/transacoes", params=params)
    assert r.status_code == 200, r.json()
    return [t["descricao"] for t in r.json()]


def test_banco_dos_testes_nao_e_o_de_producao():
    assert db_path() != DEFAULT_DB_PATH


# ---------- combinação ----------

def test_todos_os_filtros_combinados(c, cenario):
    assert filtrar(c, **COMBINADO) == ["alvo2", "alvo1"]  # mais recentes primeiro
    assert filtrar(c, **{**COMBINADO, "categoria": cenario["alimentacao"]}) == ["alvo2", "alvo1"]


@pytest.mark.parametrize(
    "removidos,incluida",
    [
        (["data_inicio"], "antes"),
        (["data_fim"], "depois"),
        (["valor_min"], "barata"),
        (["valor_max"], "cara"),
    ],
)
def test_cada_condicao_da_combinacao_exclui_a_sua_transacao(c, cenario, removidos, incluida):
    params = {k: v for k, v in COMBINADO.items() if k not in removidos}
    assert set(filtrar(c, **params)) == {"alvo1", "alvo2", incluida}


def test_combinacao_sem_categoria(c, cenario):
    params = {k: v for k, v in COMBINADO.items() if k != "categoria"}
    assert set(filtrar(c, **params)) == {"alvo1", "alvo2", "outra categoria", "sem categoria"}


def test_combinacao_sem_resultados(c, cenario):
    assert filtrar(c, categoria="transporte", valor_min=1000) == []


# ---------- filtros isolados ----------

@pytest.mark.parametrize(
    "params,esperado",
    [
        ({"categoria": "transporte"}, ["outra categoria"]),
        ({"data_inicio": "2026-08-31"}, ["depois", "alvo2"]),
        ({"data_fim": "2026-08-01"}, ["alvo1", "antes"]),
        ({"valor_min": "100"}, ["alvo2", "cara"]),
        ({"valor_max": "50"}, ["barata", "alvo1"]),
        ({"data_inicio": "2026-08-15", "data_fim": "2026-08-15"}, ["outra categoria"]),
        ({"valor_min": "49.99", "valor_max": "49.99"}, ["barata"]),
    ],
)
def test_filtro_isolado_com_limites_inclusivos(c, cenario, params, esperado):
    assert filtrar(c, **params) == esperado


def test_casas_extras_nao_alargam_a_faixa(c, cenario):
    assert filtrar(c, valor_min="100.001") == ["cara"]
    assert filtrar(c, valor_max="49.989") == []
    assert filtrar(c, valor_min="100." + "0" * 40 + "1") == ["cara"]


def test_sem_filtros_ou_vazios_lista_tudo(c, cenario):
    assert len(filtrar(c)) == 8
    assert len(filtrar(c, **{k: "" for k in COMBINADO})) == 8


# ---------- valores extremos e segurança ----------

@pytest.mark.parametrize("categoria", ["' OR 1=1 --", "9" * 20, "9" * 5000, "²"])
def test_categoria_estranha_retorna_lista_vazia(c, cenario, categoria):
    assert filtrar(c, categoria=categoria) == []


def test_valores_enormes_nao_quebram(c, cenario):
    for enorme in ["9" * 30, "1e999999"]:
        assert filtrar(c, valor_min=enorme) == []
        assert len(filtrar(c, valor_max=enorme)) == 8
    assert len(filtrar(c, valor_min="0")) == 8
    assert filtrar(c, valor_max="0") == []


# ---------- erros ----------

FORMATO = "deve estar no formato YYYY-MM-DD e ser uma data válida"


@pytest.mark.parametrize(
    "params,mensagem",
    [
        (
            {"data_inicio": "2026-08-31", "data_fim": "2026-08-01"},
            "data_inicio não pode ser maior que data_fim",
        ),
        ({"valor_min": "100", "valor_max": "50"}, "valor_min não pode ser maior que valor_max"),
        (
            {
                "data_inicio": "2026-08-31",
                "data_fim": "2026-08-01",
                "valor_min": "2",
                "valor_max": "1",
            },
            "data_inicio não pode ser maior que data_fim; "
            "valor_min não pode ser maior que valor_max",
        ),
        ({"data_inicio": "01/08/2026"}, f"data_inicio {FORMATO}"),
        ({"data_fim": "2026-02-30"}, f"data_fim {FORMATO}"),
        ({"data_fim": "2026-08-01T00:00:00"}, f"data_fim {FORMATO}"),
        ({"valor_min": "5", "valor_max": "0"}, "valor_min não pode ser maior que valor_max"),
        ({"valor_min": "abc"}, "valor_min deve ser um número"),
        ({"valor_min": "1_0"}, "valor_min deve ser um número"),
        ({"valor_max": "NaN"}, "valor_max deve ser um número"),
        ({"valor_max": "Infinity"}, "valor_max deve ser um número"),
        ({"valor_min": "-1"}, "valor_min não pode ser negativo"),
        (
            {"data_inicio": "x", "valor_max": "y"},
            f"data_inicio {FORMATO}; valor_max deve ser um número",
        ),
    ],
)
def test_filtros_invalidos_retornam_422(c, params, mensagem):
    r = c.get("/transacoes", params=params)
    assert r.status_code == 422
    assert r.json() == {"erro": mensagem}
