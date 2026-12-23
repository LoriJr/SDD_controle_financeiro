import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def c():
    with TestClient(app) as cliente:
        yield cliente


def cat(c: TestClient, nome: str) -> int:
    r = c.post("/categorias", json={"nome": nome})
    assert r.status_code == 201
    return r.json()["id"]


def trans(c: TestClient, data: str, valor, tipo: str = "saida", categoria_id: int | None = None):
    r = c.post(
        "/transacoes",
        json={
            "data": data,
            "descricao": "x",
            "valor": valor,
            "tipo": tipo,
            "categoria_id": categoria_id,
        },
    )
    assert r.status_code == 201, r.json()


# ---------- saldo ----------

def test_saldo_sem_transacoes(c):
    r = c.get("/saldo")
    assert r.status_code == 200
    assert r.json() == {"entradas": 0, "saidas": 0, "saldo": 0}


def test_saldo_considera_todos_os_meses(c):
    trans(c, "2025-01-10", 1000, "entrada")
    trans(c, "2026-08-10", 500.50, "entrada")
    trans(c, "2026-09-10", 200.25)
    assert c.get("/saldo").json() == {"entradas": 1500.5, "saidas": 200.25, "saldo": 1300.25}


def test_saldo_negativo(c):
    trans(c, "2026-08-10", 10, "entrada")
    trans(c, "2026-08-10", 25.99)
    assert c.get("/saldo").json()["saldo"] == -15.99


def test_saldo_nao_acumula_erro_de_ponto_flutuante(c):
    trans(c, "2026-08-10", 0.1, "entrada")
    trans(c, "2026-08-10", 0.2, "entrada")
    assert c.get("/saldo").json()["entradas"] == 0.3


# ---------- resumo ----------

def test_resumo_totais_e_quebra_por_categoria(c):
    alim = cat(c, "alimentacao")
    transp = cat(c, "transporte")
    salario = cat(c, "salario")
    cat(c, "lazer")  # sem gastos: não aparece
    trans(c, "2026-08-05", 5000, "entrada", salario)
    trans(c, "2026-08-10", 100.10, categoria_id=transp)
    trans(c, "2026-08-11", 200.20, categoria_id=alim)
    trans(c, "2026-08-12", 50.05, categoria_id=alim)
    trans(c, "2026-08-13", 30)

    r = c.get("/resumo", params={"mes": "2026-08"})
    assert r.status_code == 200
    assert r.json() == {
        "mes": "2026-08",
        "entradas": 5000,
        "saidas": 380.35,
        "saldo": 4619.65,
        "por_categoria": [
            {"categoria": "alimentacao", "total": 250.25},
            {"categoria": "transporte", "total": 100.1},
            {"categoria": "sem categoria", "total": 30},
        ],
    }


def test_resumo_respeita_os_limites_do_mes(c):
    trans(c, "2026-07-31", 1)
    trans(c, "2026-08-01", 10)
    trans(c, "2026-08-31", 20)
    trans(c, "2026-09-01", 2)
    trans(c, "2025-08-15", 4)
    r = c.get("/resumo", params={"mes": "2026-08"}).json()
    assert r["saidas"] == 30
    assert r["por_categoria"] == [{"categoria": "sem categoria", "total": 30}]


def test_resumo_empate_de_total_ordena_por_nome(c):
    for nome in ["transporte", "Alimentacao"]:
        trans(c, "2026-08-10", 10, categoria_id=cat(c, nome))
    r = c.get("/resumo", params={"mes": "2026-08"}).json()
    assert [p["categoria"] for p in r["por_categoria"]] == ["Alimentacao", "transporte"]


def test_resumo_so_com_entradas_tem_quebra_vazia(c):
    trans(c, "2026-08-10", 10, "entrada")
    r = c.get("/resumo", params={"mes": "2026-08"}).json()
    assert r["entradas"] == 10
    assert r["por_categoria"] == []


def test_resumo_mes_sem_transacoes(c):
    trans(c, "2026-08-10", 10)
    r = c.get("/resumo", params={"mes": "2026-02"})
    assert r.status_code == 200
    assert r.json() == {
        "mes": "2026-02",
        "entradas": 0,
        "saidas": 0,
        "saldo": 0,
        "por_categoria": [],
    }


@pytest.mark.parametrize(
    "mes",
    ["2026-13", "2026-00", "0000-01", "2026-8", "2026/08", "2026-08-01", "2026-08\n", "abc", ""],
)
def test_resumo_mes_malformado_retorna_422(c, mes):
    r = c.get("/resumo", params={"mes": mes})
    assert r.status_code == 422
    assert r.json() == {"erro": "mes deve estar no formato YYYY-MM e ser um mês válido"}


def test_resumo_mes_ausente_retorna_422(c):
    r = c.get("/resumo")
    assert r.status_code == 422
    assert r.json() == {"erro": "mes é obrigatório"}
