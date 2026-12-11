# Customer Success Dashboard · SaaS B2B

[![Abrir no Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://customer-success-analyticsgit-chdsuuu5dh3saywmrqq6gv.streamlit.app/)

**🔗 [Veja a dashboard funcionando ao vivo](https://customer-success-analyticsgit-chdsuuu5dh3saywmrqq6gv.streamlit.app/)**

Dashboard interativa de **Customer Success** feita em **Python, Streamlit, Plotly e Apache ECharts** (via [streamlit-echarts](https://github.com/andfanilo/streamlit-echarts)). Ela acompanha a saúde de uma carteira de **100 clientes** de uma plataforma SaaS B2B para agências de turismo ao longo de 2026.

> ⚠️ **Todos os dados são simulados.** Empresas, CSMs, notas e valores são fictícios e foram gerados por um script com *seed* fixa. Nenhum dado real de cliente ou empresa foi usado.

![Visão executiva](assets/01_visao_executiva.png)

## Por que este projeto

Trabalhei como Analista de Customer Success numa plataforma SaaS B2B, cuidando de onboarding, suporte e retenção. Lá ajudei a implantar e monitorar NPS, CSAT, CES, Health Score e taxa de ativação. Este projeto recria esse tipo de painel do zero, com os indicadores que um time de CS usa no dia a dia para:

- ver a saúde da carteira e **agir antes do churn**;
- acompanhar receita recorrente, **retenção (NRR/GRR)** e expansão;
- medir **ativação, adoção e uso** do produto;
- ouvir a **voz do cliente** (NPS, CSAT, CES e SLA de suporte);
- gerar uma **lista priorizada de contas**, cada uma com a próxima ação recomendada.

## O que tem na dashboard

| Aba | Indicadores e gráficos |
|---|---|
| **Visão executiva** | MRR e ARR, NRR, GRR, churn mensal de clientes, MRR em risco, NPS, CSAT, CES e Health Score médio (com minigráficos de tendência), movimentação do MRR, rosca das faixas de saúde |
| **Health Score** | Distribuição por faixa, radar dos componentes (base × saudáveis × em risco), evolução mensal das faixas, matriz Health × MRR, mapa de calor por CSM e segmento |
| **Retenção & receita** | Ponte do MRR de janeiro a dezembro (waterfall), NRR e GRR mensais, motivos de churn, churn por segmento, MRR de expansão (upgrade e usuários adicionais) |
| **Ativação & uso** | Taxa de ativação em 14 dias, Time to First Value, funil da jornada do cliente (assinatura → onboarding → ativação → adoção → saudável), usuários ativos sobre contratados, reservas criadas |
| **Voz do cliente** | Velocímetro do NPS, NPS por trimestre (promotores, neutros e detratores), temas dos comentários, CSAT e CES por canal, % de chamados dentro do SLA |
| **Carteira & ações** | Mapa da carteira (treemap de MRR por conta, colorido pelo risco), contas por nível de risco, tabela priorizada com ponto fraco e playbook recomendado, oportunidades de upsell e cross-sell, exportação em CSV |

Na barra lateral dá para filtrar por **segmento**, **CSM**, **modelo de atendimento** (Low-Touch ou Mid-Touch) e **tipo de contrato**.

### Modo claro e escuro 🌗

A dashboard tem tema claro e escuro. Para trocar, abra o menu **⋮** no canto superior direito e escolha **Light**, **Dark** ou **System** (que segue o tema do seu computador). Todos os gráficos, tanto os do Plotly quanto os do ECharts, mudam de cor na hora.

<details>
<summary>Ver mais telas</summary>

![Health Score](assets/02_health_score.png)
![Retenção e receita](assets/03_retencao_receita.png)
![Ativação e uso](assets/04_ativacao_uso.png)
![Voz do cliente](assets/05_voz_do_cliente.png)
![Carteira e ações](assets/06_carteira_acoes.png)
![Modo escuro](assets/07_modo_escuro.png)

</details>

## Definições dos indicadores

| Indicador | Como é calculado |
|---|---|
| **Churn rate (clientes)** | Clientes que cancelaram no mês ÷ clientes ativos no início do mês |
| **Revenue churn** | MRR perdido com cancelamentos ÷ MRR do início do mês |
| **NRR** (Net Revenue Retention) | MRR atual da coorte de jan/2026, já com expansões, contrações e churn, ÷ MRR dessa coorte em jan/2026 |
| **GRR** (Gross Revenue Retention) | Mesma conta do NRR, mas sem contar expansões (teto de 100%) |
| **NPS** | % promotores (9 e 10) − % detratores (0 a 6) |
| **CSAT** | % de avaliações 4 ou 5 numa escala de 1 a 5 |
| **CES** | Média da escala de 1 a 7 para "foi fácil resolver?" (quanto maior, menos esforço) |
| **Taxa de ativação** | % de novos clientes que chegaram ao primeiro valor (primeira reserva emitida) em até 14 dias |
| **TTFV** | Dias entre a assinatura e o primeiro valor percebido |
| **SLA** | % de chamados com primeira resposta no prazo (Alta 1h, Média 4h, Baixa 8h) |

### Health Score (0 a 100)

É uma média ponderada de seis componentes, cada um normalizado de 0 a 100:

| Componente | Peso | Fonte |
|---|---|---|
| Uso | 30% | Usuários ativos ÷ licenças contratadas |
| Adoção | 20% | Funcionalidades adotadas (de 8) |
| NPS | 15% | Última nota do cliente |
| Suporte | 15% | CSAT médio dos últimos 3 meses, com penalidade por excesso de chamados |
| Financeiro | 10% | Dias de atraso no pagamento |
| Relacionamento | 10% | Dias desde o último contato com o CS |

**Faixas:** Saudável ≥ 70 · Atenção de 50 a 69 · Crítico < 50

**Risco de churn**
- **Alto:** health abaixo de 50, ou abaixo de 60 com renovação anual nos próximos 90 dias ou queda de 10+ pontos em 3 meses.
- **Médio:** health abaixo de 70, queda de 10+ pontos ou último NPS de detrator.
- **Baixo:** os demais casos.

A **próxima ação** de cada conta é escolhida pelo componente mais fraco do Health Score. Por exemplo, se o problema é uso baixo, a ação sugerida é uma sessão de reativação e treinamento com os usuários inativos.

## Base de dados simulada

O arquivo [`data/base_customer_success.xlsx`](data/base_customer_success.xlsx) é gerado por [`src/gerar_dados.py`](src/gerar_dados.py) e tem estas abas:

| Aba | Conteúdo |
|---|---|
| `leia_me` | Dicionário das abas e das regras de cálculo |
| `clientes` | Uma linha por cliente: cadastro, plano, CSM, MRR, Health Score e componentes, risco, renovação |
| `mrr_mensal` | Movimentação de receita por cliente e mês |
| `uso_health_mensal` | Uso do produto e Health Score mensal |
| `nps` | Respostas de NPS com nota, categoria e tema |
| `tickets` | Chamados com canal, categoria, SLA, CSAT e CES |

A simulação conta uma história plausível. A empresa começa 2026 com cerca de 50 clientes e cresce ao longo do ano. Com um programa de CS (onboarding mais rápido e playbooks de risco), o churn mensal cai de cerca de 4% no 1º trimestre para menos de 1% no 4º. Algumas contas pioram no 2º semestre, e são elas que aparecem na lista de risco. Contas com saúde baixa têm mais chance de cancelar, de reduzir licenças e de dar notas baixas, então os indicadores conversam entre si.

## Como rodar

A versão online está no [Streamlit Community Cloud](https://customer-success-analyticsgit-chdsuuu5dh3saywmrqq6gv.streamlit.app/). Para rodar na sua máquina:

```bash
git clone https://github.com/lessadevb/customer-success-analytics.git
cd customer-success-analytics

python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -r requirements.txt

# (opcional) gerar a base de novo
python src/gerar_dados.py

streamlit run app.py
```

A dashboard abre em `http://localhost:8501`.

Para rodar os testes dos cálculos:

```bash
pip install pytest
python -m pytest -q
```

## Estrutura

```
├── app.py                  # dashboard (Streamlit)
├── src/
│   ├── gerar_dados.py      # gera a base simulada em Excel
│   ├── metricas.py         # cálculo dos KPIs (NRR, GRR, NPS, CSAT, CES...)
│   ├── graficos_echarts.py # rosca, radar, ponte do MRR, funil, velocímetro e treemap
│   └── tema.py             # paleta e estilo dos gráficos
├── data/base_customer_success.xlsx
├── tests/test_metricas.py
├── assets/                 # imagens do README
└── .streamlit/config.toml  # temas claro e escuro
```

## Tecnologias

Python · pandas · NumPy · Streamlit · Plotly · Apache ECharts (streamlit-echarts) · openpyxl · pytest

## Autor

**Bernardo Lessa Luz**, Customer Success · Onboarding, Implantação e Retenção em SaaS B2B
[LinkedIn](https://www.linkedin.com/in/bernardo-lessa-luz)
