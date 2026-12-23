import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.database import db_path
from app.main import app

TRANSACAO = {"data": "2026-12-10", "descricao": "Compra", "valor": 50, "tipo": "saida"}


def cat(c: TestClient, nome: str) -> dict:
    r = c.post("/categorias", json={"nome": nome})
    assert r.status_code == 201
    return r.json()


def trans(c: TestClient, **campos) -> dict:
    r = c.post("/transacoes", json={**TRANSACAO, **campos})
    assert r.status_code == 201, r.json()
    return r.json()


# ---------- categorias ----------

def test_criar_e_listar_categorias():
    with TestClient(app) as c:
        a = cat(c, "transporte")
        b = cat(c, "Alimentacao")
        assert a == {"id": a["id"], "nome": "transporte"}
        r = c.get("/categorias")
    assert r.status_code == 200
    assert r.json() == [b, a]  # ordenado por nome, sem diferenciar maiúsculas


def test_nome_repetido_retorna_422():
    with TestClient(app) as c:
        cat(c, "alimentação")
        for nome in ["alimentação", "ALIMENTAÇÃO", "  Alimentação  "]:
            r = c.post("/categorias", json={"nome": nome})
            assert r.status_code == 422
            assert r.json() == {"erro": "já existe uma categoria com esse nome"}
        assert len(c.get("/categorias").json()) == 1


def test_nome_vazio_ou_ausente_retorna_422():
    with TestClient(app) as c:
        assert c.post("/categorias", json={"nome": "  "}).json() == {"erro": "nome não pode ser vazio"}
        assert c.post("/categorias", json={}).json() == {"erro": "nome é obrigatório"}


@pytest.mark.parametrize(
    "nome,mensagem",
    [(123, "nome deve ser um texto"), ("a\ud800", "nome contém caracteres inválidos")],
)
def test_nome_invalido_retorna_422(nome, mensagem):
    with TestClient(app) as c:
        r = c.post(
            "/categorias",
            content=json.dumps({"nome": nome}),  # json= do cliente não envia surrogates
            headers={"content-type": "application/json"},
        )
        assert r.status_code == 422
        assert r.json() == {"erro": mensagem}


# ---------- associação ----------

def test_associar_e_editar_categoria_da_transacao():
    with TestClient(app) as c:
        alim = cat(c, "alimentacao")
        transp = cat(c, "transporte")
        t = trans(c, categoria_id=alim["id"])
        assert t["categoria_id"] == alim["id"]

        r = c.put(f"/transacoes/{t['id']}", json={**TRANSACAO, "categoria_id": transp["id"]})
        assert r.status_code == 200 and r.json()["categoria_id"] == transp["id"]

        # PUT é substituição completa: sem categoria_id, a categoria é removida
        r = c.put(f"/transacoes/{t['id']}", json=TRANSACAO)
        assert r.json()["categoria_id"] is None


def test_transacao_sem_categoria_continua_valida():
    with TestClient(app) as c:
        assert trans(c)["categoria_id"] is None


@pytest.mark.parametrize("id", [999, 2**63 - 1, 2**63, 10**20, -(10**20)])
def test_categoria_id_inexistente_retorna_422(id):
    with TestClient(app) as c:
        r = c.post("/transacoes", json={**TRANSACAO, "categoria_id": id})
        assert r.status_code == 422
        assert r.json() == {"erro": "categoria_id não existe"}
        t = trans(c)
        r = c.put(f"/transacoes/{t['id']}", json={**TRANSACAO, "categoria_id": id})
        assert r.status_code == 422
        assert r.json() == {"erro": "categoria_id não existe"}
        assert c.get("/transacoes").json() == [t]


def test_categoria_id_tipo_invalido_retorna_422():
    with TestClient(app) as c:
        r = c.post("/transacoes", json={**TRANSACAO, "categoria_id": "abc"})
    assert r.status_code == 422
    assert r.json() == {"erro": "categoria_id deve ser um número inteiro"}


# ---------- filtro ----------

def _cenario(c: TestClient):
    alim = cat(c, "alimentacao")
    transp = cat(c, "transporte")
    a1 = trans(c, descricao="Mercado", data="2026-12-01", categoria_id=alim["id"])
    a2 = trans(c, descricao="Padaria", data="2026-12-05", categoria_id=alim["id"])
    t1 = trans(c, descricao="Ônibus", categoria_id=transp["id"])
    sem = trans(c, descricao="Sem categoria")
    return alim, transp, a1, a2, t1, sem


def test_filtrar_por_nome_retorna_so_a_categoria():
    with TestClient(app) as c:
        _, _, a1, a2, _, _ = _cenario(c)
        r = c.get("/transacoes", params={"categoria": "alimentacao"})
    assert r.status_code == 200
    assert r.json() == [a2, a1]  # mais recentes primeiro


def test_filtrar_por_nome_ignora_maiusculas():
    with TestClient(app) as c:
        _, _, a1, a2, _, _ = _cenario(c)
        assert c.get("/transacoes", params={"categoria": "ALIMENTACAO"}).json() == [a2, a1]


def test_filtrar_por_id():
    with TestClient(app) as c:
        _, transp, _, _, t1, _ = _cenario(c)
        assert c.get("/transacoes", params={"categoria": str(transp["id"])}).json() == [t1]


def test_filtrar_categoria_inexistente_retorna_lista_vazia():
    with TestClient(app) as c:
        _cenario(c)
        for valor in ["lazer", "999"]:
            r = c.get("/transacoes", params={"categoria": valor})
            assert r.status_code == 200
            assert r.json() == []


def test_sem_filtro_ou_filtro_vazio_lista_tudo():
    with TestClient(app) as c:
        _cenario(c)
        assert len(c.get("/transacoes").json()) == 4
        assert len(c.get("/transacoes?categoria=").json()) == 4


# ---------- compatibilidade com bancos antigos ----------

def test_migra_banco_antigo_sem_categoria_id():
    caminho = db_path()
    conn = sqlite3.connect(caminho)
    conn.execute(
        "CREATE TABLE transacoes (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL, "
        "descricao TEXT NOT NULL, valor_centavos INTEGER NOT NULL, tipo TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO transacoes (data, descricao, valor_centavos, tipo) "
        "VALUES ('2026-11-01', 'Antiga', 1999, 'saida')"
    )
    conn.commit()
    conn.close()

    with TestClient(app) as c:
        lista = c.get("/transacoes").json()
        assert lista == [
            {"id": 1, "data": "2026-11-01", "descricao": "Antiga", "valor": 19.99,
             "tipo": "saida", "categoria_id": None}
        ]
        # transação antiga pode ser editada e ganhar categoria
        alim = cat(c, "alimentacao")
        r = c.put("/transacoes/1", json={**TRANSACAO, "categoria_id": alim["id"]})
        assert r.status_code == 200 and r.json()["categoria_id"] == alim["id"]
