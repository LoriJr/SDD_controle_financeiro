import sqlite3

from app.database import get_connection, id_possivel
from app.models.categoria import Categoria, CategoriaEntrada, chave_nome


class NomeDuplicado(Exception):
    pass


def criar(c: CategoriaEntrada) -> Categoria:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO categorias (nome, nome_chave) VALUES (?, ?)",
                (c.nome, chave_nome(c.nome)),
            )
        return Categoria(id=cur.lastrowid, nome=c.nome)
    except sqlite3.IntegrityError:
        raise NomeDuplicado() from None
    finally:
        conn.close()


def listar() -> list[Categoria]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT id, nome FROM categorias ORDER BY nome_chave").fetchall()
        return [Categoria(id=r["id"], nome=r["nome"]) for r in rows]
    finally:
        conn.close()


def existe(id: int) -> bool:
    if not id_possivel(id):
        return False
    conn = get_connection()
    try:
        return conn.execute("SELECT 1 FROM categorias WHERE id = ?", (id,)).fetchone() is not None
    finally:
        conn.close()
