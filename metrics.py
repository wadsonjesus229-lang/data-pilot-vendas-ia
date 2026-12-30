"""
Funções que calculam as métricas de negócio do DataPilot.

Regra que segura tudo: o Python calcula, a IA só explica. Por isso estas
funções são a única fonte de verdade sobre os números — tanto o painel
quanto o chat (via function calling) usam exatamente estas funções, nunca
um número "lembrado" ou inventado pelo modelo de linguagem.

As métricas de receita, pedidos, ticket médio e clientes únicos consideram
apenas pedidos concluídos (status == 'concluido'). A taxa de cancelamento,
por definição, precisa considerar todos os pedidos (concluídos + cancelados).
"""

import pandas as pd
from typing import Optional


def _filtrar(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> pd.DataFrame:
    """Aplica os filtros opcionais de categoria e período."""
    filtrado = df.copy()

    if categoria:
        filtrado = filtrado[filtrado["categoria"].str.lower() == categoria.lower()]

    if data_inicio:
        filtrado = filtrado[filtrado["data"] >= pd.to_datetime(data_inicio)]

    if data_fim:
        filtrado = filtrado[filtrado["data"] <= pd.to_datetime(data_fim)]

    return filtrado


def receita_total(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> float:
    """Soma a receita de todos os pedidos CONCLUÍDOS, com filtros opcionais."""
    f = _filtrar(df, categoria, data_inicio, data_fim)
    f = f[f["status"] == "concluido"]
    return round(float(f["receita"].sum()), 2)


def total_pedidos(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> int:
    """Conta os pedidos CONCLUÍDOS, com filtros opcionais."""
    f = _filtrar(df, categoria, data_inicio, data_fim)
    f = f[f["status"] == "concluido"]
    return int(len(f))


def ticket_medio(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> float:
    """Receita média por pedido CONCLUÍDO, com filtros opcionais."""
    f = _filtrar(df, categoria, data_inicio, data_fim)
    f = f[f["status"] == "concluido"]
    if len(f) == 0:
        return 0.0
    return round(float(f["receita"].mean()), 2)


def clientes_unicos(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> int:
    """Número de clientes distintos com pelo menos um pedido CONCLUÍDO."""
    f = _filtrar(df, categoria, data_inicio, data_fim)
    f = f[f["status"] == "concluido"]
    return int(f["cliente_id"].nunique())


def taxa_cancelamento(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> float:
    """
    Percentual de pedidos cancelados em relação ao total de pedidos
    (concluídos + cancelados) no filtro informado.
    """
    f = _filtrar(df, categoria, data_inicio, data_fim)
    total = len(f)
    if total == 0:
        return 0.0
    cancelados = len(f[f["status"] == "cancelado"])
    return round(100 * cancelados / total, 2)


def receita_por_mes(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
) -> pd.DataFrame:
    """Receita mensal (apenas pedidos concluídos), para o gráfico do painel."""
    f = df.copy()
    if categoria:
        f = f[f["categoria"].str.lower() == categoria.lower()]
    f = f[f["status"] == "concluido"]

    resultado = (
        f.groupby("ano_mes")["receita"]
        .sum()
        .reset_index()
        .sort_values("ano_mes")
    )
    resultado.columns = ["mes", "receita"]
    return resultado


def top_categorias(
    df: pd.DataFrame,
    n: int = 5,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> pd.DataFrame:
    """Categorias com maior receita (apenas pedidos concluídos)."""
    f = _filtrar(df, None, data_inicio, data_fim)
    f = f[f["status"] == "concluido"]

    resultado = (
        f.groupby("categoria")["receita"]
        .sum()
        .reset_index()
        .sort_values("receita", ascending=False)
        .head(n)
    )
    return resultado


def receita_media_por_cliente(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> float:
    """
    Métrica de evolução: receita total dividida pelo número de clientes
    únicos (apenas pedidos concluídos).
    """
    total = receita_total(df, categoria, data_inicio, data_fim)
    clientes = clientes_unicos(df, categoria, data_inicio, data_fim)
    if clientes == 0:
        return 0.0
    return round(total / clientes, 2)
