import sqlite3
from decimal import Decimal

from app.database import get_connection
from app.models.resumo import Resumo, Saldo, TotalCategoria

SEM_CATEGORIA = "sem categoria"

_PERIODO = "data BETWEEN ? AND ?"


def _para_decimal(centavos: int) -> Decimal:
    return Decimal(centavos) / 100


def _totais(conn: sqlite3.Connection, where: str = "", params: tuple = ()) -> Saldo:
    """Totais das transações; `where` é sempre um trecho fixo deste módulo, nunca entrada do usuário."""
    row = conn.execute(
        "SELECT entradas, saidas, entradas - saidas AS saldo FROM ("
        " SELECT COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor_centavos ELSE 0 END), 0) AS entradas,"
        " COALESCE(SUM(CASE WHEN tipo = 'saida' THEN valor_centavos ELSE 0 END), 0) AS saidas"
        f" FROM transacoes {where})",
        params,
    ).fetchone()
    return Saldo(
        entradas=_para_decimal(row["entradas"]),
        saidas=_para_decimal(row["saidas"]),
        saldo=_para_decimal(row["saldo"]),
    )


def saldo() -> Saldo:
    conn = get_connection()
    try:
        return _totais(conn)
    finally:
        conn.close()


def resumo(mes: str) -> Resumo:
    """Resumo de `mes` (YYYY-MM, já validado); `por_categoria` soma só as saídas."""
    # Datas são texto ISO: "-31" serve de limite superior mesmo em meses mais curtos.
    periodo = (f"{mes}-01", f"{mes}-31")
    conn = get_connection()
    try:
        totais = _totais(conn, f"WHERE {_PERIODO}", periodo)
        rows = conn.execute(
            "SELECT COALESCE(c.nome, ?) AS categoria, SUM(t.valor_centavos) AS total "
            "FROM transacoes t LEFT JOIN categorias c ON c.id = t.categoria_id "
            f"WHERE t.tipo = 'saida' AND t.{_PERIODO} "
            "GROUP BY t.categoria_id "
            "ORDER BY total DESC, COALESCE(c.nome_chave, ?)",
            (SEM_CATEGORIA, *periodo, SEM_CATEGORIA),
        ).fetchall()
    finally:
        conn.close()
    return Resumo(
        mes=mes,
        entradas=totais.entradas,
        saidas=totais.saidas,
        saldo=totais.saldo,
        por_categoria=[
            TotalCategoria(categoria=r["categoria"], total=_para_decimal(r["total"])) for r in rows
        ],
    )
