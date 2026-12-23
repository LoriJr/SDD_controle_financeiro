import sqlite3
from decimal import Decimal

from app.database import get_connection
from app.models.categoria import chave_nome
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
        categoria_id=row["categoria_id"],
    )


def _buscar(conn: sqlite3.Connection, id: int) -> Transacao | None:
    row = conn.execute("SELECT * FROM transacoes WHERE id = ?", (id,)).fetchone()
    return _da_linha(row) if row else None


def _parametros(t: TransacaoEntrada) -> tuple:
    return (t.data.isoformat(), t.descricao, _para_centavos(t.valor), t.tipo, t.categoria_id)


def criar(t: TransacaoEntrada) -> Transacao:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO transacoes (data, descricao, valor_centavos, tipo, categoria_id) "
                "VALUES (?, ?, ?, ?, ?)",
                _parametros(t),
            )
            return _buscar(conn, cur.lastrowid)
    finally:
        conn.close()


def listar(categoria: str | None = None) -> list[Transacao]:
    """Lista transações; `categoria` só com dígitos é id, senão nome (sem diferenciar maiúsculas)."""
    sql = "SELECT t.* FROM transacoes t"
    params: tuple = ()
    if categoria:
        if categoria.isdigit():
            sql += " WHERE t.categoria_id = ?"
            params = (int(categoria),)
        else:
            sql += " JOIN categorias c ON c.id = t.categoria_id WHERE c.nome_chave = ?"
            params = (chave_nome(categoria),)
    sql += " ORDER BY t.data DESC, t.id DESC"
    conn = get_connection()
    try:
        return [_da_linha(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def atualizar(id: int, t: TransacaoEntrada) -> Transacao | None:
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "UPDATE transacoes SET data = ?, descricao = ?, valor_centavos = ?, tipo = ?, "
                "categoria_id = ? WHERE id = ?",
                (*_parametros(t), id),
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
