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
