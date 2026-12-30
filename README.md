# DataPilot — Análise Inteligente de Dados com Agentes de IA

## O que o DataPilot faz

O DataPilot é um painel de vendas em Python que também conversa: você pergunta em
português e um agente de IA responde com as métricas que o próprio código calcula.
A regra que segura tudo: o **Python calcula, a IA só explica** — por isso o modelo
pode ser gratuito e nunca inventa números.

A aplicação tem dois menus:
1. **Painel de vendas** — cards com receita total, pedidos, ticket médio e taxa de
   cancelamento, filtráveis por categoria, mais um gráfico de receita mensal.
2. **Converse com os dados** — um chat onde o modelo escolhe sozinho qual função
   Python chamar (function calling) para responder, em vez de "chutar" um número.

## De onde vêm os dados

Os dados (`vendas.csv`) contêm 500 pedidos de uma loja fictícia, com colunas de
pedido, data, produto, categoria, cliente, cidade, canal de venda, quantidade,
preço unitário e status (concluído/cancelado).

## Como instalar, configurar e rodar

1. Clone o repositório e entre na pasta:
   ```bash
   git clone <link-deste-repositorio>
   cd deteccao-fraude-cartao-credito  # ou o nome da pasta clonada
   ```

2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure sua chave da OpenRouter:
   ```bash
   cp .env.example .env
   ```
   Edite o arquivo `.env` e cole sua chave gratuita, obtida em
   [openrouter.ai](https://openrouter.ai/) (seção "Keys"). O modelo padrão já
   configurado (`deepseek/deepseek-v4.1-flash:free`) suporta chamada de
   ferramentas (tool calling) e está disponível gratuitamente no momento da
   entrega deste projeto — verifique na própria OpenRouter se ele continua
   disponível, já que a lista de modelos gratuitos muda com o tempo.

4. Rode a aplicação (sempre com `streamlit run`, nunca como script comum):
   ```bash
   streamlit run app.py
   ```

5. Acesse `http://localhost:8501` no navegador.

## Estrutura do projeto

- `vendas.csv` — dados brutos de vendas.
- `data_prep.py` — lê o CSV bruto, converte datas, padroniza o status
  (que vem com variações como `concluido`/`CONCLUIDO`/`Concluido`), remove
  duplicados e cria a coluna `receita` (quantidade × preço unitário). Salva
  o resultado em `vendas_limpo.csv`, com `;` como separador e vírgula como
  decimal.
- `metrics.py` — as funções de métrica de negócio (receita total, pedidos,
  ticket médio, clientes únicos, taxa de cancelamento, receita por mês,
  top categorias e receita média por cliente), todas sobre pedidos
  **concluídos** (exceto a taxa de cancelamento, que por definição olha
  para concluídos + cancelados).
- `llm_tools.py` — a ponte com a OpenRouter: descreve cada função de
  `metrics.py` como uma ferramenta (nome, descrição, parâmetros), manda a
  pergunta do usuário para o modelo, executa a função que o modelo pedir e
  devolve o resultado real para ele formular a resposta final.
- `app.py` — a interface Streamlit (painel + chat).

## Ferramentas que o modelo pode chamar

| Função | O que calcula |
|---|---|
| `receita_total` | Soma da receita de pedidos concluídos |
| `total_pedidos` | Quantidade de pedidos concluídos |
| `ticket_medio` | Receita média por pedido concluído |
| `clientes_unicos` | Nº de clientes distintos com pedido concluído |
| `taxa_cancelamento` | % de pedidos cancelados sobre o total |
| `receita_media_por_cliente` | Receita total ÷ clientes únicos |

Todas aceitam filtros opcionais de `categoria`, `data_inicio` e `data_fim`.

## Melhoria escolhida

Foi adicionada a métrica **receita média por cliente** (`receita_media_por_cliente`),
que divide a receita total pelo número de clientes únicos — útil para entender o
valor médio gerado por cliente em determinado período ou categoria, e não apenas
o ticket médio por pedido.

## Limitações do modelo gratuito

O modelo gratuito usado tem limite de uso e velocidade variável — por isso uma
resposta pode falhar às vezes. Se isso acontecer com frequência, troque o
`OPENROUTER_MODEL` no `.env` por outro modelo gratuito da OpenRouter que também
suporte chamada de ferramentas (confirme isso na documentação do modelo antes
de trocar).

## Resultado esperado

Uma análise de dados que se consulta em linguagem natural, com um agente que
decide qual cálculo usar em vez de inventar a resposta — o painel mostra os
números, e o chat os explica, sempre a partir da mesma fonte de verdade em
Python.
