import csv
import io

import pytest
from fastapi.testclient import TestClient

from app.main import app

COLUNAS = ["id", "data", "descricao", "valor", "tipo", "categoria_id", "categoria"]


@pytest.fixture
def c():
    with TestClient(app) as cliente:
        yield cliente


def trans(c: TestClient, **campos) -> dict:
    base = {"data": "2026-08-10", "descricao": "x", "valor": 10, "tipo": "saida"}
    r = c.post("/transacoes", json={**base, **campos})
    assert r.status_code == 201, r.json()
    return r.json()


@pytest.fixture
def cenario(c):
    alim = c.post("/categorias", json={"nome": "alimentação"}).json()["id"]
    trans(c, descricao="mercado", data="2026-08-05", valor=123.4, categoria_id=alim)
    trans(c, descricao="salário", data="2026-08-01", valor=5000, tipo="entrada")
    trans(c, descricao="padaria", data="2026-09-02", valor=8, categoria_id=alim)
    return alim


def exportar(c: TestClient, **params) -> list[dict]:
    r = c.get("/export.csv", params=params)
    assert r.status_code == 200, r.text
    leitor = csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"), newline=""))
    linhas = list(leitor)
    assert leitor.fieldnames == COLUNAS
    return linhas


def test_cabecalhos_de_download(c):
    r = c.get("/export.csv")
    assert r.headers["content-type"] == "text/csv; charset=utf-8"
    assert r.headers["content-disposition"] == 'attachment; filename="export.csv"'
    assert r.content.startswith(b"\xef\xbb\xbf")  # BOM


def test_sem_transacoes_traz_so_o_cabecalho(c):
    assert exportar(c) == []


def test_exporta_todas_na_ordem_da_listagem(c, cenario):
    linhas = exportar(c)
    assert [x["descricao"] for x in linhas] == ["padaria", "mercado", "salário"]
    assert linhas[1] == {
        "id": "1",
        "data": "2026-08-05",
        "descricao": "mercado",
        "valor": "123.40",
        "tipo": "saida",
        "categoria_id": str(cenario),
        "categoria": "alimentação",
    }
    assert linhas[2]["valor"] == "5000.00"
    assert (linhas[2]["categoria_id"], linhas[2]["categoria"]) == ("", "")


@pytest.mark.parametrize(
    "params,esperado",
    [
        ({"categoria": "ALIMENTAÇÃO"}, ["padaria", "mercado"]),
        ({"data_inicio": "2026-09-01"}, ["padaria"]),
        ({"data_fim": "2026-08-01"}, ["salário"]),
        ({"valor_min": "123.40"}, ["mercado", "salário"]),
        ({"valor_max": "8"}, ["padaria"]),
        (
            {
                "categoria": "alimentação",
                "data_inicio": "2026-08-01",
                "data_fim": "2026-08-31",
                "valor_min": "100",
                "valor_max": "200",
            },
            ["mercado"],
        ),
        ({"categoria": "lazer"}, []),
    ],
)
def test_filtros_afetam_o_conteudo(c, cenario, params, esperado):
    assert [x["descricao"] for x in exportar(c, **params)] == esperado


def test_filtro_invalido_retorna_422_em_json(c):
    r = c.get("/export.csv", params={"data_inicio": "2026-08-31", "data_fim": "2026-08-01"})
    assert r.status_code == 422
    assert r.json() == {"erro": "data_inicio não pode ser maior que data_fim"}


@pytest.mark.parametrize("descricao", ['a, "b"; c', "linha 1\nlinha 2", "pão de açúcar €", "=1+1"])
def test_textos_especiais_voltam_iguais(c, descricao):
    trans(c, descricao=descricao)
    assert [x["descricao"] for x in exportar(c)] == [descricao]
