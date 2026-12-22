import sqlite3
from decimal import Decimal

from app.database import get_connection
from app.models.transacao import Transacao, TransacaoEntrada


def _para_centavos(valor: Decimal) -> int:
    return int(valor * 100)


def _da_linha(row: sqlite3.Row) -> Transacao:
    return Transacao(
        id=row["id"],
        data=row["data"],
        descricao=row["descricao"],
        valor=Decimal(row["valor_centavos"]) / 100,
        tipo=row["tipo"],
    )


def _buscar(conn: sqlite3.Connection, id: int) -> Transacao | None:
    row = conn.execute("SELECT * FROM transacoes WHERE id = ?", (id,)).fetchone()
    return _da_linha(row) if row else None


def criar(t: TransacaoEntrada) -> Transacao:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO transacoes (data, descricao, valor_centavos, tipo) "
                "VALUES (?, ?, ?, ?)",
                (t.data.isoformat(), t.descricao, _para_centavos(t.valor), t.tipo),
            )
            return _buscar(conn, cur.lastrowid)
    finally:
        conn.close()


def listar() -> list[Transacao]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM transacoes ORDER BY data DESC, id DESC"
        ).fetchall()
        return [_da_linha(r) for r in rows]
    finally:
        conn.close()


def atualizar(id: int, t: TransacaoEntrada) -> Transacao | None:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "UPDATE transacoes SET data = ?, descricao = ?, valor_centavos = ?, tipo = ? "
                "WHERE id = ?",
                (t.data.isoformat(), t.descricao, _para_centavos(t.valor), t.tipo, id),
            )
            if cur.rowcount == 0:
                return None
            return _buscar(conn, id)
    finally:
        conn.close()


def excluir(id: int) -> bool:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute("DELETE FROM transacoes WHERE id = ?", (id,))
            return cur.rowcount > 0
    finally:
        conn.close()
