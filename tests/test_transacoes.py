import json

import pytest
from fastapi.testclient import TestClient

from app.main import app


def novo_cliente() -> TestClient:
    return TestClient(app)


def test_post_retorna_201_com_id():
    with novo_cliente() as c:
        r = c.post(
            "/transacoes",
            json={"data": "2026-12-01", "descricao": "Salário", "valor": 5000, "tipo": "entrada"},
        )
    assert r.status_code == 201
    corpo = r.json()
    assert isinstance(corpo["id"], int)
    assert corpo == {
        "id": corpo["id"],
        "data": "2026-12-01",
        "descricao": "Salário",
        "valor": 5000.0,
        "tipo": "entrada",
        "categoria_id": None,
    }


def test_valor_tem_duas_casas():
    with novo_cliente() as c:
        r = c.post(
            "/transacoes",
            json={"data": "2026-12-01", "descricao": "Café", "valor": 7.456, "tipo": "saida"},
        )
    assert r.json()["valor"] == 7.46


def test_get_lista_mais_recentes_primeiro():
    with novo_cliente() as c:
        for d in ["2026-12-05", "2026-12-20", "2026-11-30"]:
            c.post("/transacoes", json={"data": d, "descricao": d, "valor": 10, "tipo": "saida"})
        r = c.get("/transacoes")
    assert r.status_code == 200
    assert [t["data"] for t in r.json()] == ["2026-12-20", "2026-12-05", "2026-11-30"]


def test_persiste_apos_reinicio():
    with novo_cliente() as c:
        criada = c.post(
            "/transacoes",
            json={"data": "2026-12-10", "descricao": "Mercado", "valor": 123.45, "tipo": "saida"},
        ).json()
    with novo_cliente() as c:  # novo ciclo de lifespan = reinício do app
        lista = c.get("/transacoes").json()
    assert criada in lista


def test_tipo_invalido_retorna_422_no_formato_padrao():
    with novo_cliente() as c:
        r = c.post(
            "/transacoes",
            json={"data": "2026-12-10", "descricao": "X", "valor": 1, "tipo": "outro"},
        )
    assert r.status_code == 422
    assert set(r.json()) == {"erro"}


# ---------- Aula 2: edição, exclusão e validação ----------


VALIDA = {"data": "2026-12-10", "descricao": "Mercado", "valor": 100, "tipo": "saida"}


def criar(c: TestClient, **campos) -> dict:
    r = c.post("/transacoes", json={**VALIDA, **campos})
    assert r.status_code == 201
    return r.json()


def test_put_altera_campos_e_reflete_no_get():
    with novo_cliente() as c:
        t = criar(c)
        novo = {"data": "2026-12-11", "descricao": "Salário", "valor": 4500.5, "tipo": "entrada"}
        r = c.put(f"/transacoes/{t['id']}", json=novo)
        assert r.status_code == 200
        esperado = {"id": t["id"], **novo, "categoria_id": None}
        assert r.json() == esperado
        assert c.get("/transacoes").json() == [esperado]


def test_delete_remove_e_depois_retorna_404():
    with novo_cliente() as c:
        t = criar(c)
        r = c.delete(f"/transacoes/{t['id']}")
        assert r.status_code == 204
        assert r.content == b""
        assert c.get("/transacoes").json() == []
        assert c.delete(f"/transacoes/{t['id']}").status_code == 404
        assert c.put(f"/transacoes/{t['id']}", json=VALIDA).status_code == 404


@pytest.mark.parametrize("id", [999, 2**63 - 1, 2**63, 10**20, -(10**20)])
def test_id_inexistente_retorna_404(id):
    with novo_cliente() as c:
        for r in (c.put(f"/transacoes/{id}", json=VALIDA), c.delete(f"/transacoes/{id}")):
            assert r.status_code == 404
            assert r.json() == {"erro": "Transação não encontrada"}


def corpo_json(dados: dict) -> dict:
    """Argumentos da requisição com escapes \\uXXXX (o json= do cliente não envia surrogates)."""
    return {"content": json.dumps(dados), "headers": {"content-type": "application/json"}}


INVALIDOS = [
    ({"valor": 0}, "valor deve ser maior que zero"),
    ({"valor": -10}, "valor deve ser maior que zero"),
    ({"valor": 0.001}, "valor deve ser maior que zero"),
    ({"valor": "abc"}, "valor deve ser um número"),
    ({"valor": True}, "valor deve ser um número"),
    ({"valor": "1_0"}, "valor deve ser um número"),
    ({"valor": "NaN"}, "valor deve ser um número"),
    ({"valor": "Infinity"}, "valor deve ser um número"),
    ({"categoria_id": True}, "categoria_id deve ser um número inteiro"),
    ({"valor": 1000000000}, "valor deve ser no máximo 999999999.99"),
    ({"valor": 1e20}, "valor deve ser no máximo 999999999.99"),
    ({"valor": "1e999999"}, "valor deve ser no máximo 999999999.99"),
    ({"valor": -1e30}, "valor deve ser maior que zero"),
    ({"tipo": "outro"}, "tipo deve ser 'entrada' ou 'saida'"),
    ({"tipo": "Entrada"}, "tipo deve ser 'entrada' ou 'saida'"),
    ({"data": "10/12/2026"}, "data deve estar no formato YYYY-MM-DD e ser uma data válida"),
    ({"data": "2026-02-30"}, "data deve estar no formato YYYY-MM-DD e ser uma data válida"),
    ({"data": "2026-12-01T00:00:00"}, "data deve estar no formato YYYY-MM-DD e ser uma data válida"),
    ({"data": 1700000000}, "data deve estar no formato YYYY-MM-DD e ser uma data válida"),
    ({"descricao": ""}, "descricao não pode ser vazia"),
    ({"descricao": "   "}, "descricao não pode ser vazia"),
    ({"descricao": 123}, "descricao deve ser um texto"),
    ({"descricao": "a\ud800"}, "descricao contém caracteres inválidos"),
]


@pytest.mark.parametrize("campos,mensagem", INVALIDOS)
def test_post_invalido_retorna_422(campos, mensagem):
    with novo_cliente() as c:
        r = c.post("/transacoes", **corpo_json({**VALIDA, **campos}))
    assert r.status_code == 422
    assert r.json() == {"erro": mensagem}


@pytest.mark.parametrize("campos,mensagem", INVALIDOS)
def test_put_invalido_retorna_422_e_nao_altera(campos, mensagem):
    with novo_cliente() as c:
        t = criar(c)
        r = c.put(f"/transacoes/{t['id']}", **corpo_json({**VALIDA, **campos}))
        assert r.status_code == 422
        assert r.json() == {"erro": mensagem}
        assert c.get("/transacoes").json() == [t]


def test_campo_ausente_e_multiplos_erros():
    with novo_cliente() as c:
        r = c.post("/transacoes", json={"data": "x", "valor": -1, "tipo": "saida"})
    assert r.status_code == 422
    assert r.json() == {
        "erro": "data deve estar no formato YYYY-MM-DD e ser uma data válida; "
        "descricao é obrigatório; valor deve ser maior que zero"
    }


def test_valor_maximo_e_aceito():
    with novo_cliente() as c:
        assert criar(c, valor=999999999.99)["valor"] == 999999999.99


def test_descricao_tem_espacos_removidos():
    with novo_cliente() as c:
        assert criar(c, descricao="  Padaria  ")["descricao"] == "Padaria"


def test_mesma_data_lista_ultima_registrada_primeiro():
    with novo_cliente() as c:
        ids = [criar(c)["id"] for _ in range(3)]
        assert [t["id"] for t in c.get("/transacoes").json()] == ids[::-1]


def test_meio_centavo_arredonda_para_cima():
    with novo_cliente() as c:
        assert criar(c, valor="0.125")["valor"] == 0.13


@pytest.mark.parametrize(
    "corpo,status,mensagem",
    [
        (b"{", 422, "corpo da requisição não é um JSON válido"),
        (b"", 422, "corpo da requisição é obrigatório"),
        (b"[]", 422, "corpo da requisição deve ser um objeto JSON"),
        (b"\xff\xfe{", 400, "não foi possível ler o corpo da requisição"),
    ],
)
def test_corpo_invalido(corpo, status, mensagem):
    with novo_cliente() as c:
        r = c.post("/transacoes", content=corpo, headers={"content-type": "application/json"})
    assert r.status_code == status
    assert r.json() == {"erro": mensagem}


def test_rota_e_metodo_inexistentes_em_portugues():
    with novo_cliente() as c:
        r = c.get("/nada")
        assert (r.status_code, r.json()) == (404, {"erro": "rota não encontrada"})
        r = c.patch("/transacoes")
        assert (r.status_code, r.json()) == (405, {"erro": "método não permitido"})
