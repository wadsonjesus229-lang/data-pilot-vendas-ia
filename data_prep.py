"""
Preparação dos dados do DataPilot.

Lê vendas.csv (dados brutos), converte datas, padroniza o status, remove
duplicados e cria a coluna de receita (quantidade * preço unitário).
Salva o arquivo limpo com ';' como separador e vírgula como separador decimal,
no padrão usado pelo restante do projeto (métricas, painel e chat).
"""

import pandas as pd


RAW_PATH = "vendas.csv"
CLEAN_PATH = "vendas_limpo.csv"


def preparar_dados(raw_path: str = RAW_PATH) -> pd.DataFrame:
    df = pd.read_csv(raw_path)

    # Datas no formato datetime
    df["data"] = pd.to_datetime(df["data"], errors="coerce")

    # Padroniza o status (vem com variações: 'concluido', 'CONCLUIDO', 'Concluido'...)
    df["status"] = df["status"].str.strip().str.lower()
    df["status"] = df["status"].replace({
        "concluido": "concluido",
        "cancelado": "cancelado",
    })

    # Remove duplicados (considerando o pedido inteiro)
    antes = len(df)
    df = df.drop_duplicates()
    depois = len(df)
    if antes != depois:
        print(f"Removidos {antes - depois} pedidos duplicados.")

    # Remove linhas sem data válida (se houver)
    df = df.dropna(subset=["data"])

    # Cria a coluna de receita
    df["receita"] = df["quantidade"] * df["preco_unitario"]

    # Colunas auxiliares de período, úteis para filtros e para o gráfico mensal
    df["ano_mes"] = df["data"].dt.to_period("M").astype(str)

    return df


def salvar_dados_limpos(df: pd.DataFrame, clean_path: str = CLEAN_PATH) -> None:
    df.to_csv(clean_path, sep=";", decimal=",", index=False)


def carregar_dados_limpos(clean_path: str = CLEAN_PATH) -> pd.DataFrame:
    df = pd.read_csv(clean_path, sep=";", decimal=",")
    df["data"] = pd.to_datetime(df["data"])
    return df


if __name__ == "__main__":
    df = preparar_dados()
    salvar_dados_limpos(df)
    print(f"Dados preparados: {len(df)} pedidos salvos em {CLEAN_PATH}")
    print(df.head())
