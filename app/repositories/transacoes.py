import sqlite3
from decimal import Decimal

from app.database import get_connection
from app.models.transacao import Transacao, TransacaoCriar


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


def criar(t: TransacaoCriar) -> Transacao:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO transacoes (data, descricao, valor_centavos, tipo) "
                "VALUES (?, ?, ?, ?)",
                (t.data.isoformat(), t.descricao, _para_centavos(t.valor), t.tipo),
            )
            row = conn.execute(
                "SELECT * FROM transacoes WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return _da_linha(row)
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
