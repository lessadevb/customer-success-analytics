"""Paleta e estilo padrão dos gráficos (Plotly)."""

import plotly.graph_objects as go

# Paleta categórica validada para daltonismo (usar sempre nesta ordem).
# As cores funcionam sobre fundo claro e escuro. Textos, eixos e grades NÃO têm
# cor fixa: o tema do Streamlit (claro ou escuro) define essas cores no navegador,
# então os gráficos acompanham na hora quando o visitante troca o tema.
AZUL = "#257de0"
LARANJA = "#f47230"
VERDE_AGUA = "#00b894"
AMARELO = "#f2a600"
VERMELHO = "#ec4647"
CINZA = "#9c9c9c"

# Cores de status (reservadas: só para saúde / risco, sempre com rótulo)
STATUS = {"Saudável": "#0aac23", "Atenção": "#fbb315", "Crítico": "#dc3c3d"}
RISCO = {"Baixo": "#0aac23", "Médio": "#fbb315", "Alto": "#dc3c3d"}
NPS_CORES = {"Promotores": "#0aac23", "Neutros": "#a3a3a3", "Detratores": "#dc3c3d"}

# Neutros semitransparentes: ficam discretos tanto no claro quanto no escuro
GRADE = "rgba(128,128,128,0.22)"
TEXTO_NEUTRO = "#8a8a8a"
ESCALA_SEQ = ["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"]

MESES_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def mes_curto(datas):
    return [MESES_PT[d.month - 1] for d in datas]


def estilo(fig: go.Figure, altura: int = 320, legenda: bool = True, titulo: str | None = None) -> go.Figure:
    fig.update_layout(
        height=altura,
        margin=dict(l=8, r=8, t=40 if titulo else 12, b=8),
        title=dict(text=titulo, font=dict(size=15), x=0, xanchor="left") if titulo else None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12),
        showlegend=legenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None,
                    bgcolor="rgba(0,0,0,0)"),
        bargap=0.35,
    )
    fig.update_xaxes(showgrid=False, linecolor=GRADE, ticks="", title=None)
    fig.update_yaxes(gridcolor=GRADE, zeroline=False, linecolor=GRADE, ticks="", title=None)
    return fig
