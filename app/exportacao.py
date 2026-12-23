import csv
import io

from app.models.transacao import TransacaoExportada

COLUNAS = ("id", "data", "descricao", "valor", "tipo", "categoria_id", "categoria")


def gerar_csv(transacoes: list[TransacaoExportada]) -> str:
    """Extrato em CSV: cabeçalho sempre presente, valor com 2 casas e campos nulos vazios."""
    saida = io.StringIO(newline="")
    escritor = csv.writer(saida)
    escritor.writerow(COLUNAS)
    escritor.writerows(
        (t.id, t.data.isoformat(), t.descricao, f"{t.valor:.2f}", t.tipo, t.categoria_id, t.categoria)
        for t in transacoes
    )
    return saida.getvalue()
