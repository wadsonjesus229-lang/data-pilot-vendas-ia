"""
DataPilot — Análise Inteligente de Dados com Agentes de IA

Aplicação Streamlit com dois menus:
1. Painel de vendas: cards de métricas, filtro por categoria e gráfico de
   receita mensal (Plotly).
2. Converse com os dados: chat que usa um modelo de linguagem (via
   OpenRouter) com function calling para responder perguntas de negócio
   usando as métricas reais calculadas em Python — o modelo nunca inventa
   números.

Rode com: streamlit run app.py
"""

import os
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv

from data_prep import preparar_dados, salvar_dados_limpos, carregar_dados_limpos, CLEAN_PATH
from metrics import (
    receita_total,
    total_pedidos,
    ticket_medio,
    clientes_unicos,
    taxa_cancelamento,
    receita_por_mes,
)
from llm_tools import responder_pergunta

load_dotenv()

st.set_page_config(page_title="DataPilot", page_icon="📊", layout="wide")


@st.cache_data
def obter_dados():
    if not os.path.exists(CLEAN_PATH):
        df = preparar_dados()
        salvar_dados_limpos(df)
    return carregar_dados_limpos()


df = obter_dados()

st.sidebar.title("📊 DataPilot")
pagina = st.sidebar.radio("Menu", ["Painel de vendas", "Converse com os dados"])

categorias = sorted(df["categoria"].unique().tolist())
categoria_selecionada = st.sidebar.selectbox(
    "Filtrar por categoria", ["Todas"] + categorias
)
categoria_filtro = None if categoria_selecionada == "Todas" else categoria_selecionada


if pagina == "Painel de vendas":
    st.title("DataPilot")
    st.caption("Visão consolidada das vendas por categoria e período.")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Receita total", f"R$ {receita_total(df, categoria_filtro):,.2f}")
    col2.metric("Pedidos", total_pedidos(df, categoria_filtro))
    col3.metric("Ticket médio", f"R$ {ticket_medio(df, categoria_filtro):,.2f}")
    col4.metric("Taxa de cancelamento", f"{taxa_cancelamento(df, categoria_filtro)}%")

    st.subheader("Receita por mês")
    receita_mensal = receita_por_mes(df, categoria_filtro)
    if len(receita_mensal) > 0:
        fig = px.line(
            receita_mensal, x="mes", y="receita", markers=True,
            labels={"mes": "Mês", "receita": "Receita (R$)"},
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem pedidos concluídos para essa categoria no período.")

    st.subheader("Clientes únicos (concluídos)")
    st.metric("Clientes únicos", clientes_unicos(df, categoria_filtro))

elif pagina == "Converse com os dados":
    st.title("Converse com os dados")
    st.caption(
        "Pergunte em português sobre receita, pedidos, ticket médio, "
        "clientes ou cancelamentos — o modelo escolhe a métrica certa e o "
        "Python calcula o número de verdade."
    )

    api_key = os.getenv("OPENROUTER_API_KEY")
    model = os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash:free")

    if not api_key:
        st.warning(
            "Nenhuma OPENROUTER_API_KEY encontrada. Copie `.env.example` "
            "para `.env`, adicione sua chave gratuita do OpenRouter e "
            "reinicie o app."
        )
    else:
        if "mensagens_chat" not in st.session_state:
            st.session_state.mensagens_chat = []

        for autor, texto in st.session_state.mensagens_chat:
            with st.chat_message(autor):
                st.write(texto)

        pergunta = st.chat_input("Ex.: Qual foi a receita de Eletrônicos em outubro?")

        if pergunta:
            st.session_state.mensagens_chat.append(("user", pergunta))
            with st.chat_message("user"):
                st.write(pergunta)

            with st.chat_message("assistant"):
                with st.spinner("Calculando..."):
                    try:
                        resposta = responder_pergunta(pergunta, df, api_key, model)
                    except Exception as e:
                        resposta = f"Ocorreu um erro ao consultar o modelo: {e}"
                st.write(resposta)

            st.session_state.mensagens_chat.append(("assistant", resposta))
