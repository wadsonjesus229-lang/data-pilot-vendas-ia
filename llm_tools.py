"""
Camada de IA do DataPilot: liga o chat a um modelo de linguagem pelo
OpenRouter e troca o contexto bruto por "ferramentas" (function calling).

A regra de ouro: o modelo NUNCA inventa números. Ele só decide QUAL função
Python chamar (entre as descritas em FERRAMENTAS) e com quais parâmetros,
a partir da pergunta em português do usuário. O Python executa a função de
verdade (em metrics.py) sobre os dados reais, e o resultado volta para o
modelo apenas para ele formular a resposta em linguagem natural — nunca
para ele "calcular" nada por conta própria.
"""

import os
import json
import requests
import pandas as pd

from metrics import (
    receita_total,
    total_pedidos,
    ticket_medio,
    clientes_unicos,
    taxa_cancelamento,
    receita_media_por_cliente,
)

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Mapa nome-da-ferramenta -> função Python real que será executada
FUNCOES_DISPONIVEIS = {
    "receita_total": receita_total,
    "total_pedidos": total_pedidos,
    "ticket_medio": ticket_medio,
    "clientes_unicos": clientes_unicos,
    "taxa_cancelamento": taxa_cancelamento,
    "receita_media_por_cliente": receita_media_por_cliente,
}

# Descrição de cada ferramenta no formato esperado pela API (compatível com
# o padrão "tools" da OpenAI, que o OpenRouter também segue).
FERRAMENTAS = [
    {
        "type": "function",
        "function": {
            "name": "receita_total",
            "description": "Retorna a soma da receita de todos os pedidos CONCLUÍDOS, podendo filtrar por categoria e/ou período.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string", "description": "Nome da categoria de produto para filtrar (opcional)."},
                    "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD (opcional)."},
                    "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD (opcional)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "total_pedidos",
            "description": "Retorna a quantidade de pedidos CONCLUÍDOS, podendo filtrar por categoria e/ou período.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string", "description": "Nome da categoria de produto para filtrar (opcional)."},
                    "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD (opcional)."},
                    "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD (opcional)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ticket_medio",
            "description": "Retorna o valor médio (receita média) por pedido CONCLUÍDO, podendo filtrar por categoria e/ou período.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string", "description": "Nome da categoria de produto para filtrar (opcional)."},
                    "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD (opcional)."},
                    "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD (opcional)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clientes_unicos",
            "description": "Retorna o número de clientes distintos com pelo menos um pedido CONCLUÍDO, podendo filtrar por categoria e/ou período.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string", "description": "Nome da categoria de produto para filtrar (opcional)."},
                    "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD (opcional)."},
                    "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD (opcional)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "taxa_cancelamento",
            "description": "Retorna o percentual de pedidos cancelados em relação ao total de pedidos (concluídos + cancelados), podendo filtrar por categoria e/ou período.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string", "description": "Nome da categoria de produto para filtrar (opcional)."},
                    "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD (opcional)."},
                    "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD (opcional)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "receita_media_por_cliente",
            "description": "Retorna a receita total dividida pelo número de clientes únicos (apenas pedidos concluídos), podendo filtrar por categoria e/ou período.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string", "description": "Nome da categoria de produto para filtrar (opcional)."},
                    "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD (opcional)."},
                    "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD (opcional)."},
                },
                "required": [],
            },
        },
    },
]

SYSTEM_PROMPT = """Você é o assistente do DataPilot, um painel de vendas.
Você NUNCA calcula ou inventa números sozinho: toda métrica deve vir de uma
chamada de função (tool call) para as ferramentas disponíveis, que executam
código Python real sobre os dados verdadeiros da loja.
Se a pergunta do usuário não tiver relação com vendas/pedidos/clientes,
explique educadamente que você só responde sobre os dados do painel.
Responda sempre em português, de forma clara e direta."""


def _chamar_openrouter(mensagens: list, api_key: str, model: str) -> dict:
    resposta = requests.post(
        url=OPENROUTER_API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps({
            "model": model,
            "messages": mensagens,
            "tools": FERRAMENTAS,
        }),
        timeout=60,
    )
    resposta.raise_for_status()
    return resposta.json()


def responder_pergunta(pergunta: str, df: pd.DataFrame, api_key: str, model: str) -> str:
    """
    Recebe a pergunta do usuário em português, deixa o modelo escolher qual
    função chamar (se precisar), executa a função de verdade em cima do
    DataFrame, e devolve a resposta final já formulada pelo modelo.
    """
    mensagens = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": pergunta},
    ]

    primeira_resposta = _chamar_openrouter(mensagens, api_key, model)
    mensagem_modelo = primeira_resposta["choices"][0]["message"]

    tool_calls = mensagem_modelo.get("tool_calls")

    if not tool_calls:
        # O modelo decidiu que não precisa de nenhuma métrica (ex.: perguntas
        # fora do escopo de vendas) e respondeu diretamente.
        return mensagem_modelo.get("content", "Não consegui gerar uma resposta.")

    mensagens.append(mensagem_modelo)

    for chamada in tool_calls:
        nome_funcao = chamada["function"]["name"]
        argumentos = json.loads(chamada["function"]["arguments"] or "{}")

        funcao = FUNCOES_DISPONIVEIS.get(nome_funcao)
        if funcao is None:
            resultado = f"Ferramenta '{nome_funcao}' não existe."
        else:
            resultado = funcao(df, **argumentos)

        mensagens.append({
            "role": "tool",
            "tool_call_id": chamada["id"],
            "name": nome_funcao,
            "content": json.dumps(resultado, ensure_ascii=False),
        })

    resposta_final = _chamar_openrouter(mensagens, api_key, model)
    return resposta_final["choices"][0]["message"].get("content", "")
