"""
Dashboard de Customer Success — SaaS B2B (dados simulados)

Rodar:
    pip install -r requirements.txt
    streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_echarts import st_echarts as _st_echarts

from src import graficos_echarts as ge
from src import metricas as m
from src.tema import (AMARELO, AZUL, CINZA, LARANJA, NPS_CORES, RISCO, STATUS, TINTA, TINTA_2, VERDE_AGUA,
                      VERMELHO, estilo, mes_curto)

st.set_page_config(page_title="Customer Success | Dashboard", page_icon="📈", layout="wide")

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
      [data-testid="stMetricValue"] {font-size: 1.65rem;}
      [data-testid="stMetricLabel"] p {font-size: 0.85rem; color: #666;}
      .aviso {font-size: 0.8rem; color: #666;}
      h3 {margin-top: 0.2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------
# Dados e filtros
# --------------------------------------------------------------------------
@st.cache_data
def dados_base():
    return m.carregar_dados()


dados = dados_base()
clientes_all = dados["clientes"]

with st.sidebar:
    st.header("Filtros")
    segmentos = st.multiselect("Segmento", sorted(clientes_all["segmento"].unique()),
                               placeholder="Todos")
    csms = st.multiselect("CSM responsável", sorted(clientes_all["csm_responsavel"].unique()),
                          placeholder="Todos")
    modelos = st.multiselect("Modelo de atendimento", sorted(clientes_all["modelo_atendimento"].unique()),
                             placeholder="Todos")
    contratos = st.multiselect("Tipo de contrato", sorted(clientes_all["tipo_contrato"].unique()),
                               placeholder="Todos")
    st.divider()
    st.markdown(
        "<p class='aviso'>⚠️ <b>Dados 100% simulados</b> para fins de portfólio. "
        "Empresas, pessoas e números são fictícios.</p>"
        "<p class='aviso'>Período: jan a dez/2026 · 100 clientes de uma plataforma SaaS B2B "
        "para agências de turismo.</p>",
        unsafe_allow_html=True,
    )

sel = clientes_all
for col, valores in [("segmento", segmentos), ("csm_responsavel", csms),
                     ("modelo_atendimento", modelos), ("tipo_contrato", contratos)]:
    if valores:
        sel = sel[sel[col].isin(valores)]

if sel.empty:
    st.warning("Nenhum cliente com esses filtros.")
    st.stop()

d = m.filtrar(dados, set(sel["cliente_id"]))
clientes, mrr, uso, nps_df, tickets = d["clientes"], d["mrr_mensal"], d["uso_health_mensal"], d["nps"], d["tickets"]
ativos = clientes[clientes["status"] == "Ativo"]
mov = m.movimento_mrr(mrr)
mov["mes_txt"] = mes_curto(mov["mes"])
nrr, grr = m.nrr_grr_periodo(mrr)
nps_q = m.nps_trimestral(nps_df)
sup_q = m.suporte_trimestral(tickets)


def st_echarts(opcoes: dict, **kwargs):
    """ECharts com fundo transparente, para combinar com os cards."""
    return _st_echarts({"backgroundColor": "transparent", **opcoes}, **kwargs)


def fmt_brl(v: float) -> str:
    return f"R$ {v:,.0f}".replace(",", ".")


def fmt_pct(v: float, casas: int = 1) -> str:
    return "—" if pd.isna(v) else f"{v:.{casas}f}%".replace(".", ",")


def fmt_num(v: float, casas: int = 1) -> str:
    return "—" if pd.isna(v) else f"{v:.{casas}f}".replace(".", ",")


def valor_q(df: pd.DataFrame, col: str, q: str) -> float:
    linha = df[df["trimestre"] == q]
    return linha[col].iloc[0] if len(linha) else np.nan


def delta_txt(atual: float, anterior: float, sufixo: str = " p.p.", casas: int = 1) -> str | None:
    if pd.isna(atual) or pd.isna(anterior):
        return None
    return f"{atual - anterior:+.{casas}f}".replace(".", ",") + f"{sufixo} vs Q3"


# --------------------------------------------------------------------------
# Cabeçalho
# --------------------------------------------------------------------------
st.title("Customer Success · Saúde da carteira")
st.caption(
    f"{len(ativos)} clientes ativos de {len(clientes)} no filtro · referência: dez/2026 · "
    "dados simulados"
)

aba_exec, aba_health, aba_ret, aba_adocao, aba_voc, aba_carteira = st.tabs(
    ["Visão executiva", "Health Score", "Retenção & receita", "Ativação & uso", "Voz do cliente",
     "Carteira & ações"]
)

# ==========================================================================
# 1. VISÃO EXECUTIVA
# ==========================================================================
with aba_exec:
    q1 = mov[mov["mes"].dt.quarter == 1]
    q4 = mov[mov["mes"].dt.quarter == 4]
    churn_q1 = q1["clientes_churn"].sum() / q1["clientes_inicio"].sum() * 100
    churn_q4 = q4["clientes_churn"].sum() / q4["clientes_inicio"].sum() * 100
    churn_ano = mov["clientes_churn"].sum() / mov["clientes_inicio"].replace(0, np.nan).mean() * 100
    mrr_atual = mov["mrr"].iloc[-1]
    mrr_jan = mov["mrr_inicio"].iloc[0]
    mrr_risco = ativos.loc[ativos["risco_churn"] == "Alto", "mrr"].sum()

    c = st.columns(4)
    c[0].metric("MRR atual", fmt_brl(mrr_atual),
                f"{(mrr_atual / mrr_jan - 1) * 100:+.0f}% no ano".replace(".", ",") if mrr_jan else None,
                border=True, chart_data=mov["mrr"].round(0).tolist(), chart_type="area",
                help=f"Receita recorrente mensal em dez/2026. ARR = {fmt_brl(mrr_atual * 12)}.")
    c[1].metric("Net Revenue Retention (12m)", fmt_pct(nrr), border=True, delta_color="off", delta_arrow="off",
                chart_data=mov["nrr_mensal_%"].fillna(100).round(1).tolist(), chart_type="line",
                delta=f"GRR {fmt_pct(grr)}",
                help="Coorte de clientes pagantes em jan/2026: MRR de hoje (com expansões, contrações e "
                     "churn) ÷ MRR de jan. GRR = mesma conta sem contar expansões.")
    c[2].metric("Churn mensal de clientes (Q4)", fmt_pct(churn_q4),
                f"{churn_q4 - churn_q1:+.1f}".replace(".", ",") + " p.p. vs Q1", delta_color="inverse",
                border=True, chart_data=mov["churn_logo_%"].fillna(0).round(2).tolist(), chart_type="bar",
                help="Clientes cancelados no trimestre ÷ soma dos clientes ativos no início de cada mês "
                     f"(média mensal). Churn acumulado no ano ≈ {fmt_pct(churn_ano)} da base média.")
    c[3].metric("MRR em risco alto", fmt_brl(mrr_risco),
                f"{(ativos['risco_churn'] == 'Alto').sum()} contas", delta_color="off", delta_arrow="off", border=True,
                chart_data=uso[uso["faixa_health"] == "Crítico"].groupby("mes")["cliente_id"].size()
                .reindex(mov["mes"], fill_value=0).tolist(), chart_type="bar",
                help="Soma do MRR das contas ativas classificadas com risco de churn ALTO. "
                     "O minigráfico mostra quantas contas estavam na faixa Crítica em cada mês.")

    nps_q4, nps_q3 = valor_q(nps_q, "nps", "Q4"), valor_q(nps_q, "nps", "Q3")
    csat_q4, csat_q3 = valor_q(sup_q, "csat", "Q4"), valor_q(sup_q, "csat", "Q3")
    ces_q4, ces_q3 = valor_q(sup_q, "ces", "Q4"), valor_q(sup_q, "ces", "Q3")
    hs_atual = ativos["health_score"].mean()
    hs_ant = uso[uso["mes"] == uso["mes"].max() - pd.DateOffset(months=3)]["health_score"].mean()

    c = st.columns(4)
    c[0].metric("NPS (Q4)", fmt_num(nps_q4, 0), delta_txt(nps_q4, nps_q3, " pts", 0), border=True,
                chart_data=nps_q["nps"].round(0).tolist(), chart_type="line",
                help="% promotores (9-10) − % detratores (0-6) das respostas do trimestre.")
    c[1].metric("CSAT (Q4)", fmt_pct(csat_q4, 0), delta_txt(csat_q4, csat_q3, " p.p.", 1), border=True,
                chart_data=sup_q["csat"].round(1).tolist(), chart_type="line",
                help="% de avaliações 4 ou 5 (escala 1-5) após o atendimento.")
    c[2].metric("CES (Q4)", fmt_num(ces_q4, 2) + " / 7", delta_txt(ces_q4, ces_q3, "", 2), border=True,
                chart_data=sup_q["ces"].round(2).tolist(), chart_type="line",
                help="Customer Effort Score: média da escala 1-7 para 'foi fácil resolver?'. "
                     "Quanto maior, menor o esforço do cliente.")
    c[3].metric("Health Score médio", fmt_num(hs_atual, 1),
                f"{hs_atual - hs_ant:+.1f}".replace(".", ",") + " pts vs set" if not pd.isna(hs_ant) else None,
                border=True, chart_data=uso.groupby("mes")["health_score"].mean().round(1).tolist(),
                help="Média do Health Score (0-100) das contas ativas. Metodologia na aba Health Score.")

    st.write("")
    col1, col2 = st.columns([1.35, 1])
    with col1:
        with st.container(border=True):
            st.markdown("**Movimentação do MRR por mês**")
            fig = go.Figure()
            for nome, coluna, cor, sinal in [("Novo", "novo", AZUL, 1), ("Expansão", "expansao", VERDE_AGUA, 1),
                                             ("Contração", "contracao", LARANJA, -1), ("Churn", "churn", VERMELHO, -1)]:
                fig.add_bar(x=mov["mes_txt"], y=mov[coluna] * sinal, name=nome, marker_color=cor,
                            marker_line=dict(color="white", width=1),
                            hovertemplate=f"<b>%{{x}}</b><br>{nome}: R$ %{{customdata:,.0f}}<extra></extra>",
                            customdata=mov[coluna])
            fig.update_layout(barmode="relative")
            fig.update_yaxes(tickprefix="R$ ", tickformat="~s")
            st.plotly_chart(estilo(fig, 330), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Churn mensal de clientes**")
            fig = go.Figure()
            fig.add_bar(x=mov["mes_txt"], y=mov["churn_logo_%"], marker_color=VERMELHO, name="Churn de clientes",
                        customdata=np.stack([mov["clientes_churn"], mov["clientes_inicio"]], axis=1),
                        hovertemplate="<b>%{x}</b><br>Churn: %{y:.1f}%<br>%{customdata[0]:.0f} de "
                                      "%{customdata[1]:.0f} clientes<extra></extra>")
            media_q1 = churn_q1
            fig.add_hline(y=media_q1, line=dict(color=CINZA, dash="dot", width=1.5),
                          annotation_text=f"média Q1: {fmt_pct(media_q1)}", annotation_position="top right",
                          annotation_font_color=TINTA_2)
            fig.update_yaxes(ticksuffix="%", rangemode="tozero")
            st.plotly_chart(estilo(fig, 330, legenda=False), width="stretch")

    col1, col2 = st.columns([1.35, 1])
    with col1:
        with st.container(border=True):
            st.markdown("**MRR e base ativa**")
            fig = go.Figure()
            fig.add_scatter(x=mov["mes_txt"], y=mov["mrr"], mode="lines+markers", line=dict(color=AZUL, width=2.5),
                            marker=dict(size=7), fill="tozeroy", fillcolor="rgba(37,125,224,0.08)", name="MRR",
                            customdata=mov["clientes_fim"],
                            hovertemplate="<b>%{x}</b><br>MRR: R$ %{y:,.0f}<br>Clientes ativos: "
                                          "%{customdata:.0f}<extra></extra>")
            fig.update_yaxes(tickprefix="R$ ", tickformat="~s", rangemode="tozero")
            st.plotly_chart(estilo(fig, 280, legenda=False), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Contas ativas por faixa de Health Score**")
            cont = ativos["faixa_health"].value_counts()
            mrr_faixa = ativos.groupby("faixa_health")["mrr"].sum()
            st_echarts(ge.rosca_faixas(cont, mrr_faixa), height="262px", key="rosca_faixas")

# ==========================================================================
# 2. HEALTH SCORE
# ==========================================================================
COMPONENTES = {"hs_uso": ("Uso", 30), "hs_adocao": ("Adoção de funcionalidades", 20), "hs_nps": ("NPS", 15),
               "hs_suporte": ("Suporte (CSAT e volume)", 15), "hs_financeiro": ("Financeiro (adimplência)", 10),
               "hs_relacionamento": ("Relacionamento com CS", 10)}

with aba_health:
    with st.expander("Como o Health Score é calculado", expanded=False):
        st.markdown(
            "O Health Score vai de 0 a 100 e é a média ponderada de seis componentes, cada um normalizado de 0 a 100:\n\n"
            + "\n".join(f"- **{nome}** · peso {peso}%" for nome, peso in COMPONENTES.values())
            + "\n\n**Faixas:** Saudável ≥ 70 · Atenção 50–69 · Crítico < 50.\n\n"
              "**Risco de churn:** *Alto* quando o health está abaixo de 50, ou abaixo de 60 com renovação anual nos "
              "próximos 90 dias ou queda de 10+ pontos em 3 meses. *Médio* quando está abaixo de 70, caiu 10+ pontos "
              "ou a última nota de NPS foi de detrator."
        )

    col1, col2 = st.columns([1, 1])
    with col1:
        with st.container(border=True):
            st.markdown("**Distribuição do Health Score (contas ativas)**")
            fig = px.histogram(ativos, x="health_score", color="faixa_health", nbins=20,
                               color_discrete_map=STATUS, category_orders={"faixa_health": list(STATUS)},
                               labels={"health_score": "Health Score", "faixa_health": "Faixa"})
            fig.update_traces(marker_line=dict(color="white", width=1),
                              hovertemplate="Health %{x}<br>%{y} contas<extra></extra>")
            fig.add_vline(x=50, line=dict(color=CINZA, dash="dot", width=1))
            fig.add_vline(x=70, line=dict(color=CINZA, dash="dot", width=1))
            fig.update_layout(bargap=0.05)
            st.plotly_chart(estilo(fig, 320), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Componentes do Health Score: base × contas saudáveis × contas em risco**")
            nomes_radar = ["Uso", "Adoção", "NPS", "Suporte", "Financeiro", "Relacionamento"]
            grupos = {"Média da base": [ativos[k].mean() for k in COMPONENTES]}
            saudaveis = ativos[ativos["faixa_health"] == "Saudável"]
            em_risco = ativos[ativos["risco_churn"].isin(["Alto", "Médio"])]
            if len(saudaveis):
                grupos["Contas saudáveis"] = [saudaveis[k].mean() for k in COMPONENTES]
            if len(em_risco):
                grupos["Risco alto ou médio"] = [em_risco[k].mean() for k in COMPONENTES]
            st_echarts(ge.radar_componentes(grupos, nomes_radar), height="320px", key="radar_health")

    col1, col2 = st.columns([1, 1])
    with col1:
        with st.container(border=True):
            st.markdown("**Evolução das faixas de saúde (% das contas)**")
            ev = uso.groupby(["mes", "faixa_health"]).size().unstack(fill_value=0)
            ev = ev.div(ev.sum(axis=1), axis=0) * 100
            fig = go.Figure()
            for faixa in ["Crítico", "Atenção", "Saudável"]:
                if faixa in ev:
                    fig.add_bar(x=mes_curto(ev.index), y=ev[faixa], name=faixa, marker_color=STATUS[faixa],
                                marker_line=dict(color="white", width=1),
                                hovertemplate=f"<b>%{{x}}</b><br>{faixa}: %{{y:.0f}}%<extra></extra>")
            fig.update_layout(barmode="stack")
            fig.update_yaxes(ticksuffix="%", range=[0, 100])
            st.plotly_chart(estilo(fig, 320), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Health Score × MRR (cada ponto é uma conta)**")
            fig = px.scatter(ativos, x="health_score", y="mrr", color="risco_churn", color_discrete_map=RISCO,
                             category_orders={"risco_churn": ["Baixo", "Médio", "Alto"]},
                             custom_data=["cliente", "plano_atual", "csm_responsavel"],
                             labels={"risco_churn": "Risco"})
            fig.update_traces(marker=dict(size=10, line=dict(color="white", width=1.5), opacity=0.9),
                              hovertemplate="<b>%{customdata[0]}</b><br>Health: %{x:.0f} · MRR: R$ %{y:,.0f}"
                                            "<br>%{customdata[1]} · CSM %{customdata[2]}<extra></extra>")
            fig.add_vline(x=50, line=dict(color=CINZA, dash="dot", width=1))
            fig.add_vline(x=70, line=dict(color=CINZA, dash="dot", width=1))
            fig.update_yaxes(tickprefix="R$ ")
            fig.update_xaxes(title="Health Score", showgrid=True, gridcolor="#f0f0f0")
            st.plotly_chart(estilo(fig, 320), width="stretch")

    with st.container(border=True):
        st.markdown("**Health Score médio por CSM e segmento**")
        piv = ativos.pivot_table(index="csm_responsavel", columns="segmento", values="health_score", aggfunc="mean")
        fig = px.imshow(piv.round(1), text_auto=".0f", aspect="auto", zmin=40, zmax=90,
                        color_continuous_scale=["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])
        fig.update_traces(hovertemplate="%{y} · %{x}<br>Health médio: %{z:.1f}<extra></extra>")
        fig.update_layout(coloraxis_colorbar=dict(title=None, thickness=10))
        fig.update_xaxes(side="top")
        st.plotly_chart(estilo(fig, 260, legenda=False), width="stretch")

# ==========================================================================
# 3. RETENÇÃO & RECEITA
# ==========================================================================
with aba_ret:
    exp_mrr = mov["expansao"].sum()
    c = st.columns(4)
    c[0].metric("NRR (12m)", fmt_pct(nrr), border=True, help="Net Revenue Retention da coorte de jan/2026.")
    c[1].metric("GRR (12m)", fmt_pct(grr), border=True, help="Gross Revenue Retention: retenção sem expansão.")
    c[2].metric("MRR de expansão no ano", fmt_brl(exp_mrr), border=True,
                help="Upsell (upgrade de plano) + cross-sell de usuários adicionais.")
    c[3].metric("MRR perdido por churn no ano", fmt_brl(mov["churn"].sum()), border=True)

    with st.container(border=True):
        st.markdown("**Ponte do MRR: de janeiro a dezembro**")
        st_echarts(ge.ponte_mrr(mov["mrr_inicio"].iloc[0], mov["novo"].sum(), mov["expansao"].sum(),
                                mov["contracao"].sum(), mov["churn"].sum(), mov["mrr"].iloc[-1]),
                   height="300px", key="ponte_mrr")

    col1, col2 = st.columns([1.3, 1])
    with col1:
        with st.container(border=True):
            st.markdown("**NRR e GRR mensais**")
            fig = go.Figure()
            fig.add_scatter(x=mov["mes_txt"], y=mov["nrr_mensal_%"], name="NRR", mode="lines+markers",
                            line=dict(color=AZUL, width=2.5), marker=dict(size=7),
                            hovertemplate="<b>%{x}</b><br>NRR: %{y:.1f}%<extra></extra>")
            fig.add_scatter(x=mov["mes_txt"], y=mov["grr_mensal_%"], name="GRR", mode="lines+markers",
                            line=dict(color=LARANJA, width=2.5), marker=dict(size=7),
                            hovertemplate="<b>%{x}</b><br>GRR: %{y:.1f}%<extra></extra>")
            fig.add_hline(y=100, line=dict(color=CINZA, dash="dot", width=1))
            fig.update_yaxes(ticksuffix="%")
            st.plotly_chart(estilo(fig, 320), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Motivos de churn**")
            churned = clientes[clientes["status"] == "Churn"]
            mot = churned.groupby("motivo_churn").agg(contas=("cliente_id", "size"), mrr=("mrr_perdido", "sum"))
            mot = mot.sort_values("contas")
            fig = go.Figure(go.Bar(x=mot["contas"], y=mot.index, orientation="h", marker_color=VERMELHO,
                                   text=mot["contas"], textposition="outside", textfont=dict(color=TINTA),
                                   customdata=mot["mrr"],
                                   hovertemplate="%{y}<br>%{x} contas · R$ %{customdata:,.0f} de MRR<extra></extra>"))
            fig.update_xaxes(visible=False, range=[0, max(mot["contas"].max(), 1) * 1.25])
            fig.update_yaxes(showgrid=False)
            st.plotly_chart(estilo(fig, 320, legenda=False), width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("**Churn de clientes por segmento (ano)**")
            base_seg = clientes[clientes["data_inicio"] < "2026-12-01"]
            seg = base_seg.groupby("segmento").agg(total=("cliente_id", "size"),
                                                   churn=("status", lambda s: (s == "Churn").sum()))
            seg["taxa"] = seg["churn"] / seg["total"] * 100
            fig = go.Figure(go.Bar(x=seg.index, y=seg["taxa"], marker_color=VERMELHO, width=0.5,
                                   text=[fmt_pct(v, 0) for v in seg["taxa"]], textposition="outside",
                                   textfont=dict(color=TINTA), customdata=np.stack([seg["churn"], seg["total"]], 1),
                                   hovertemplate="%{x}<br>%{customdata[0]} de %{customdata[1]} clientes"
                                                 "<extra></extra>"))
            fig.update_yaxes(ticksuffix="%", range=[0, max(seg["taxa"].max(), 1) * 1.3])
            st.plotly_chart(estilo(fig, 280, legenda=False), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Expansão: upgrades e usuários adicionais por mês**")
            exp = mrr[mrr["movimento"].isin(["Upgrade de plano", "Expansão (usuários)"])]
            exp = exp.groupby(["mes", "movimento"])["expansao"].sum().unstack(fill_value=0).reindex(mov["mes"], fill_value=0)
            fig = go.Figure()
            for nome, cor in [("Upgrade de plano", AZUL), ("Expansão (usuários)", VERDE_AGUA)]:
                if nome in exp:
                    fig.add_bar(x=mes_curto(exp.index), y=exp[nome], name=nome, marker_color=cor,
                                marker_line=dict(color="white", width=1),
                                hovertemplate=f"<b>%{{x}}</b><br>{nome}: R$ %{{y:,.0f}}<extra></extra>")
            fig.update_layout(barmode="stack")
            fig.update_yaxes(tickprefix="R$ ")
            st.plotly_chart(estilo(fig, 280), width="stretch")

# ==========================================================================
# 4. ATIVAÇÃO & USO
# ==========================================================================
with aba_adocao:
    novos = clientes[clientes["data_inicio"] >= "2026-01-01"].copy()
    taxa_ativ = novos["ativado_em_14_dias"].mean() * 100 if len(novos) else np.nan
    ttfv_med = novos["dias_ate_primeiro_valor"].median() if len(novos) else np.nan
    ult = uso[uso["mes"] == uso["mes"].max()]
    pct_usuarios = ult["usuarios_ativos"].sum() / max(ult["usuarios_contratados"].sum(), 1) * 100
    feats = ult["features_adotadas"].mean()

    c = st.columns(4)
    c[0].metric("Taxa de ativação (14 dias)", fmt_pct(taxa_ativ, 0), border=True,
                help="% dos clientes que entraram em 2026 e chegaram ao primeiro valor (primeira reserva emitida) em até 14 dias.")
    c[1].metric("Time to First Value (mediana)", f"{fmt_num(ttfv_med, 0)} dias", border=True,
                help="Dias entre a assinatura e o primeiro marco de valor (ex.: primeira reserva emitida).")
    c[2].metric("Usuários ativos / contratados", fmt_pct(pct_usuarios, 0), border=True,
                help="Em dez/2026, considerando todas as contas ativas do filtro.")
    c[3].metric("Funcionalidades adotadas (média)", f"{fmt_num(feats, 1)} de 8", border=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("**Onboarding por trimestre de entrada: TTFV e ativação**")
            novos["coorte"] = novos["data_inicio"].dt.to_period("Q").astype(str).str[-2:]
            co = novos.groupby("coorte").agg(ttfv=("dias_ate_primeiro_valor", "median"),
                                             ativ=("ativado_em_14_dias", "mean"),
                                             n=("cliente_id", "size")).reset_index()
            fig = go.Figure(go.Bar(
                x=co["coorte"], y=co["ttfv"], marker_color=AZUL, width=0.5,
                customdata=np.stack([co["n"], co["ativ"] * 100], 1),
                hovertemplate="<b>%{x}</b><br>TTFV mediano: %{y:.0f} dias<br>Ativação em 14 dias: "
                              "%{customdata[1]:.0f}%<br>%{customdata[0]} novos clientes<extra></extra>"))
            for _, r in co.iterrows():
                fig.add_annotation(x=r["coorte"], y=r["ttfv"], yshift=18, showarrow=False,
                                   text=f"<b>{r['ttfv']:.0f} dias</b><br>{r['ativ'] * 100:.0f}% ativados em 14d",
                                   font=dict(color=TINTA, size=12))
            fig.update_yaxes(ticksuffix=" d", range=[0, max(co["ttfv"].max(), 1) * 1.4])
            st.plotly_chart(estilo(fig, 300, legenda=False), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**% de usuários ativos sobre contratados**")
            u = uso.groupby("mes")[["usuarios_ativos", "usuarios_contratados"]].sum()
            u["pct"] = u["usuarios_ativos"] / u["usuarios_contratados"] * 100
            fig = go.Figure(go.Scatter(x=mes_curto(u.index), y=u["pct"], mode="lines+markers",
                                       line=dict(color=AZUL, width=2.5), marker=dict(size=7),
                                       hovertemplate="<b>%{x}</b><br>%{y:.1f}% dos usuários ativos<extra></extra>"))
            fig.update_yaxes(ticksuffix="%", range=[0, 100])
            st.plotly_chart(estilo(fig, 300, legenda=False), width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("**Jornada dos clientes que entraram em 2026**")
            ult_cli = ult.set_index("cliente_id")
            hs_atual_cli = clientes.set_index("cliente_id")["health_score"]
            etapa1 = novos
            etapa2 = etapa1[etapa1["data_onboarding_concluido"] <= pd.Timestamp("2026-12-31")]
            etapa3 = etapa2[etapa2["ativado_em_14_dias"]]
            etapa4 = etapa3[etapa3["cliente_id"].map(ult_cli["features_adotadas"]).fillna(0) >= 4]
            etapa5 = etapa4[etapa4["cliente_id"].map(hs_atual_cli).fillna(0) >= 70]
            etapas = [("Assinaram", len(etapa1)), ("Concluíram o onboarding", len(etapa2)),
                      ("Ativados em 14 dias", len(etapa3)), ("Usam 4+ funcionalidades", len(etapa4)),
                      ("Saudáveis hoje", len(etapa5))]
            st_echarts(ge.funil_onboarding(etapas), height="280px", key="funil_onboarding")
    with col2:
        with st.container(border=True):
            st.markdown("**Reservas criadas na plataforma por mês**")
            r = uso.groupby("mes")["reservas_criadas"].sum()
            fig = go.Figure(go.Bar(x=mes_curto(r.index), y=r.values, marker_color=VERDE_AGUA,
                                   hovertemplate="<b>%{x}</b><br>%{y:,} reservas<extra></extra>"))
            st.plotly_chart(estilo(fig, 280, legenda=False), width="stretch")

# ==========================================================================
# 5. VOZ DO CLIENTE
# ==========================================================================
with aba_voc:
    sla_q4 = valor_q(sup_q, "sla", "Q4")
    tmr_q4 = valor_q(sup_q, "tempo_1a_resposta_h", "Q4")
    c = st.columns(4)
    c[0].metric("NPS (Q4)", fmt_num(nps_q4, 0), delta_txt(nps_q4, nps_q3, " pts", 0), border=True)
    c[1].metric("CSAT (Q4)", fmt_pct(csat_q4, 0), delta_txt(csat_q4, csat_q3), border=True)
    c[2].metric("CES (Q4)", fmt_num(ces_q4, 2) + " / 7", delta_txt(ces_q4, ces_q3, "", 2), border=True)
    c[3].metric("Chamados dentro do SLA (Q4)", fmt_pct(sla_q4, 0), border=True,
                help=f"SLA de 1ª resposta: Alta 1h · Média 4h · Baixa 8h. Mediana de 1ª resposta no Q4: "
                     f"{fmt_num(tmr_q4, 1)} h.")

    col0, col1, col2 = st.columns([0.8, 1.1, 1.1])
    with col0:
        with st.container(border=True):
            st.markdown("**NPS do 4º trimestre**")
            st_echarts(ge.velocimetro_nps(nps_q4 if not pd.isna(nps_q4) else 0, "NPS Q4"), height="250px",
                       key="gauge_nps")
            st.caption("Abaixo de 0: crítico · 0 a 50: bom · acima de 50: excelente")
    with col1:
        with st.container(border=True):
            st.markdown("**NPS por trimestre: composição das respostas**")
            fig = go.Figure()
            for nome, col in [("Detratores", "detratores"), ("Neutros", "neutros"), ("Promotores", "promotores")]:
                fig.add_bar(x=nps_q["trimestre"], y=nps_q[col], name=nome, marker_color=NPS_CORES[nome],
                            marker_line=dict(color="white", width=1),
                            hovertemplate=f"<b>%{{x}}</b><br>{nome}: %{{y:.0f}}%<extra></extra>")
            fig.update_layout(barmode="stack")
            fig.update_yaxes(ticksuffix="%", range=[0, 112])
            for _, r in nps_q.iterrows():
                fig.add_annotation(x=r["trimestre"], y=106, text=f"<b>NPS {r['nps']:.0f}</b>", showarrow=False,
                                   font=dict(color=TINTA, size=12))
            st.plotly_chart(estilo(fig, 320), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Temas citados nos comentários do NPS**")
            temas = nps_df.groupby(["tema_principal", "categoria"]).size().reset_index(name="n")
            ordem = temas.groupby("tema_principal")["n"].sum().sort_values().index
            fig = go.Figure()
            for cat, nome in [("Detrator", "Detratores"), ("Neutro", "Neutros"), ("Promotor", "Promotores")]:
                t = temas[temas["categoria"] == cat].set_index("tema_principal").reindex(ordem)["n"].fillna(0)
                fig.add_bar(y=ordem, x=t.values, name=nome, orientation="h", marker_color=NPS_CORES[nome],
                            marker_line=dict(color="white", width=1),
                            hovertemplate=f"%{{y}}<br>{nome}: %{{x:.0f}} menções<extra></extra>")
            fig.update_layout(barmode="stack")
            fig.update_yaxes(showgrid=False)
            st.plotly_chart(estilo(fig, 320), width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("**CSAT e CES por canal de atendimento**")
            canal = tickets.groupby("canal").agg(csat=("csat", m.csat), ces=("ces", m.ces),
                                                 chamados=("ticket_id", "size")).sort_values("chamados", ascending=False)
            canal_fmt = canal.assign(
                csat=canal["csat"].map(lambda v: fmt_pct(v, 0)),
                ces=canal["ces"].map(lambda v: fmt_num(v, 2)),
            ).rename(columns={"csat": "CSAT", "ces": "CES (1-7)", "chamados": "Chamados"})
            canal_fmt.index.name = "Canal"
            st.dataframe(canal_fmt, width="stretch")
            st.markdown("**Chamados por categoria**")
            cat = tickets["categoria"].value_counts().sort_values()
            fig = go.Figure(go.Bar(x=cat.values, y=cat.index, orientation="h", marker_color=AZUL,
                                   hovertemplate="%{y}: %{x} chamados<extra></extra>"))
            fig.update_yaxes(showgrid=False)
            st.plotly_chart(estilo(fig, 220, legenda=False), width="stretch")
    with col2:
        with st.container(border=True):
            st.markdown("**Suporte por trimestre: % dentro do SLA e CSAT**")
            fig = go.Figure()
            fig.add_scatter(x=sup_q["trimestre"], y=sup_q["sla"], name="Dentro do SLA", mode="lines+markers+text",
                            line=dict(color=AZUL, width=2.5), marker=dict(size=8),
                            text=[fmt_pct(v, 0) for v in sup_q["sla"]], textposition="top center",
                            textfont=dict(color=TINTA_2), hovertemplate="%{x}: %{y:.1f}% no SLA<extra></extra>")
            fig.add_scatter(x=sup_q["trimestre"], y=sup_q["csat"], name="CSAT", mode="lines+markers+text",
                            line=dict(color=LARANJA, width=2.5), marker=dict(size=8),
                            text=[fmt_pct(v, 0) for v in sup_q["csat"]], textposition="bottom center",
                            textfont=dict(color=TINTA_2), hovertemplate="%{x}: CSAT %{y:.1f}%<extra></extra>")
            fig.update_yaxes(ticksuffix="%", range=[50, 105])
            st.plotly_chart(estilo(fig, 300), width="stretch")
            st.caption("Volume de chamados por trimestre: " +
                       " · ".join(f"{r.trimestre}: {r.tickets}" for r in sup_q.itertuples()))

# ==========================================================================
# 6. CARTEIRA & AÇÕES
# ==========================================================================
with aba_carteira:
    cart = ativos.copy()
    cart["ponto_fraco"] = cart.apply(m.pior_componente, axis=1)
    cart["acao_recomendada"] = cart.apply(m.acao_recomendada, axis=1)
    cart["tendencia_health_3m"] = cart["tendencia_health_3m"].round(0) + 0.0
    cart["ultima_nota_nps"] = pd.to_numeric(cart["ultima_nota_nps"], errors="coerce").map(
        lambda v: "sem resposta" if pd.isna(v) else f"{v:.0f}")
    cart["dias_ate_renovacao"] = (cart["proxima_renovacao"] - pd.Timestamp("2026-12-31")).dt.days
    ordem_risco = {"Alto": 0, "Médio": 1, "Baixo": 2}
    cart = cart.sort_values(["risco_churn", "health_score"], key=lambda s: s.map(ordem_risco) if s.name == "risco_churn" else s)

    c = st.columns(4)
    for i, risco in enumerate(["Alto", "Médio", "Baixo"]):
        sub = cart[cart["risco_churn"] == risco]
        icone = {"Alto": "🔴", "Médio": "🟡", "Baixo": "🟢"}[risco]
        c[i].metric(f"{icone} Risco {risco.lower()}", f"{len(sub)} contas", fmt_brl(sub["mrr"].sum()) + " MRR",
                    delta_color="off", delta_arrow="off", border=True)
    opp = cart[cart["oportunidade_expansao"]]
    c[3].metric("⬆️ Oportunidades de expansão", f"{len(opp)} contas", "health ≥ 75 e uso ≥ 85% das licenças",
                delta_color="off", delta_arrow="off", border=True)

    with st.container(border=True):
        st.markdown("**Mapa da carteira: MRR por conta, agrupado por segmento (cor = risco de churn)**")
        st_echarts(ge.treemap_carteira(cart), height="380px", key="treemap_carteira")
        st.caption("🟢 risco baixo · 🟡 risco médio · 🔴 risco alto. Passe o mouse numa conta para ver MRR, health e CSM.")

    filtro_risco = st.segmented_control("Mostrar contas com risco", ["Alto", "Médio", "Baixo"],
                                        selection_mode="multi", default=["Alto", "Médio"])
    vis = cart[cart["risco_churn"].isin(filtro_risco or ["Alto", "Médio", "Baixo"])]
    colunas = {
        "cliente": "Cliente", "risco_churn": "Risco", "health_score": "Health", "tendencia_health_3m": "Δ 3 meses",
        "mrr": "MRR", "plano_atual": "Plano", "csm_responsavel": "CSM",
        "ultima_nota_nps": "Último NPS", "proxima_renovacao": "Renovação",
        "ponto_fraco": "Ponto fraco", "acao_recomendada": "Próxima ação (playbook)",
    }
    st.dataframe(
        vis[list(colunas)].rename(columns=colunas),
        width="stretch", hide_index=True, height=420,
        column_config={
            "Health": st.column_config.ProgressColumn("Health", min_value=0, max_value=100, format="%.0f", width="small"),
            "Δ 3 meses": st.column_config.NumberColumn(format="%+.0f"),
            "MRR": st.column_config.NumberColumn(format="R$ %.0f"),
            "Renovação": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Próxima ação (playbook)": st.column_config.TextColumn(width="large"),
        },
    )
    st.download_button("Baixar lista (CSV)", vis[list(colunas)].rename(columns=colunas).to_csv(index=False, sep=";")
                       .encode("utf-8-sig"), file_name="carteira_cs.csv", mime="text/csv")

    with st.container(border=True):
        st.markdown("**Oportunidades de expansão (upsell / cross-sell)**")
        if opp.empty:
            st.info("Nenhuma conta atende aos critérios com os filtros atuais.")
        else:
            st.dataframe(
                opp.sort_values("mrr", ascending=False)[["cliente", "plano_atual", "mrr", "health_score", "usuarios_ativos", "usuarios_contratados",
                     "csm_responsavel"]].rename(columns={
                    "cliente": "Cliente", "plano_atual": "Plano", "mrr": "MRR", "health_score": "Health",
                    "usuarios_ativos": "Usuários ativos", "usuarios_contratados": "Licenças",
                    "csm_responsavel": "CSM"}),
                width="stretch", hide_index=True,
                column_config={"MRR": st.column_config.NumberColumn(format="R$ %.0f"),
                               "Health": st.column_config.NumberColumn(format="%.0f")},
            )
