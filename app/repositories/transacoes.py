import sqlite3
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from app.database import MAX_INTEIRO, get_connection, id_possivel
from app.models.categoria import chave_nome
from app.models.transacao import (
    DUAS_CASAS,
    FiltrosTransacao,
    Transacao,
    TransacaoEntrada,
    TransacaoExportada,
)


def _para_centavos(valor: Decimal) -> int:
    return int(valor * 100)


def _limite_centavos(valor: Decimal, arredondamento: str) -> int:
    """Limite de filtro em centavos: o mínimo sobe e o máximo desce, para não incluir valores fora da faixa."""
    valor = min(valor, Decimal(MAX_INTEIRO // 100))
    return _para_centavos(valor.quantize(DUAS_CASAS, rounding=arredondamento))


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


def _condicoes(f: FiltrosTransacao) -> tuple[list[str], list]:
    """Condições SQL (textos fixos) e seus parâmetros, na mesma ordem."""
    condicoes: list[str] = []
    params: list = []

    def adicionar(condicao: str, param) -> None:
        condicoes.append(condicao)
        params.append(param)

    if f.categoria:
        # Só dígitos é id; senão é nome (sem diferenciar maiúsculas).
        if f.categoria.isdecimal():
            adicionar("t.categoria_id = ?", int(min(Decimal(f.categoria), MAX_INTEIRO)))
        else:
            adicionar("c.nome_chave = ?", chave_nome(f.categoria))
    if f.data_inicio:
        adicionar("t.data >= ?", f.data_inicio.isoformat())
    if f.data_fim:
        adicionar("t.data <= ?", f.data_fim.isoformat())
    if f.valor_min is not None:
        adicionar("t.valor_centavos >= ?", _limite_centavos(f.valor_min, ROUND_CEILING))
    if f.valor_max is not None:
        adicionar("t.valor_centavos <= ?", _limite_centavos(f.valor_max, ROUND_FLOOR))
    return condicoes, params


def _consultar(filtros: FiltrosTransacao) -> list[sqlite3.Row]:
    condicoes, params = _condicoes(filtros)
    sql = (
        "SELECT t.*, c.nome AS categoria "
        "FROM transacoes t LEFT JOIN categorias c ON c.id = t.categoria_id"
    )
    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY t.data DESC, t.id DESC"
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def listar(filtros: FiltrosTransacao) -> list[Transacao]:
    """Lista as transações que satisfazem todos os filtros informados."""
    return [_da_linha(r) for r in _consultar(filtros)]


def listar_para_exportar(filtros: FiltrosTransacao) -> list[TransacaoExportada]:
    """O mesmo que `listar`, com o nome da categoria."""
    return [
        TransacaoExportada(**_da_linha(r).model_dump(mode="python"), categoria=r["categoria"])
        for r in _consultar(filtros)
    ]


def atualizar(id: int, t: TransacaoEntrada) -> Transacao | None:
    if not id_possivel(id):
        return None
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
    if not id_possivel(id):
        return False
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute("DELETE FROM transacoes WHERE id = ?", (id,))
            return cur.rowcount > 0
    finally:
        conn.close()
