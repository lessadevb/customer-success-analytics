"""
Gráficos feitos com Apache ECharts (biblioteca streamlit-echarts).

Cada função devolve o dicionário de opções do ECharts. A dashboard só
chama `st_echarts(opcoes)`. Assim os gráficos ficam fáceis de testar
e de reaproveitar.
"""

from __future__ import annotations

import pandas as pd

from src.tema import AZUL, CINZA, LARANJA, RISCO, STATUS, TINTA, TINTA_2, VERDE_AGUA, VERMELHO

FONTE = {"fontFamily": "Inter, Segoe UI, sans-serif", "color": TINTA_2}
TOOLTIP = {"backgroundColor": "#ffffff", "borderColor": "#e7e7e7", "textStyle": {"color": TINTA, "fontSize": 12}}


def _js(codigo: str, reserva: str):
    """Usa JsCode quando a biblioteca está disponível (dentro do Streamlit)."""
    try:
        from streamlit_echarts import JsCode
        return JsCode(codigo)
    except Exception:  # fora do Streamlit (ex.: testes) fica o formato simples
        return reserva


def _brl(v: float) -> str:
    return f"R$ {v:,.0f}".replace(",", ".")


# --------------------------------------------------------------------------
# Rosca: contas por faixa de saúde
# --------------------------------------------------------------------------
def rosca_faixas(contagem: pd.Series, mrr_por_faixa: pd.Series) -> dict:
    total = int(contagem.sum())
    dados = [
        {"name": faixa, "value": int(contagem.get(faixa, 0)), "itemStyle": {"color": STATUS[faixa]},
         "mrr": _brl(mrr_por_faixa.get(faixa, 0))}
        for faixa in ["Saudável", "Atenção", "Crítico"]
    ]
    return {
        "textStyle": FONTE,
        "tooltip": {**TOOLTIP, "trigger": "item", "formatter": _js(
            "function (p) { return '<b>' + p.name + '</b>: ' + p.value + ' contas (' + Math.round(p.percent) + "
            "'%)<br/>MRR: ' + p.data.mrr; }", "{b}: {c} contas")},
        "legend": {"bottom": 0, "icon": "circle", "textStyle": {"color": TINTA_2}},
        "title": {"text": str(total), "subtext": "contas ativas", "left": "center", "top": "34%",
                  "textStyle": {"fontSize": 30, "fontWeight": 600, "color": TINTA},
                  "subtextStyle": {"fontSize": 12, "color": TINTA_2}},
        "series": [{
            "type": "pie", "radius": ["52%", "74%"], "center": ["50%", "45%"],
            "itemStyle": {"borderColor": "#fff", "borderWidth": 3, "borderRadius": 6},
            "label": {"show": True, "formatter": "{b}\n{c} contas", "color": TINTA, "fontSize": 12},
            "labelLine": {"length": 8, "length2": 8},
            "emphasis": {"scale": True, "scaleSize": 6},
            "data": dados,
        }],
    }


# --------------------------------------------------------------------------
# Radar: componentes do Health Score por grupo de contas
# --------------------------------------------------------------------------
def radar_componentes(grupos: dict[str, list[float]], nomes: list[str]) -> dict:
    cores = [AZUL, STATUS["Saudável"], RISCO["Alto"]]
    return {
        "textStyle": FONTE,
        "tooltip": {**TOOLTIP, "trigger": "item"},
        "legend": {"bottom": 0, "icon": "roundRect", "textStyle": {"color": TINTA_2}},
        "radar": {
            "indicator": [{"name": n, "max": 100} for n in nomes],
            "radius": "62%", "center": ["50%", "47%"], "splitNumber": 4,
            "axisName": {"color": TINTA_2, "fontSize": 11},
            "splitLine": {"lineStyle": {"color": "#e7e7e7"}},
            "splitArea": {"areaStyle": {"color": ["#ffffff", "#fafafa"]}},
            "axisLine": {"lineStyle": {"color": "#e7e7e7"}},
        },
        "series": [{
            "type": "radar", "symbolSize": 6,
            "data": [
                {"name": nome, "value": [round(v, 1) for v in valores],
                 "lineStyle": {"color": cores[i % len(cores)], "width": 2},
                 "itemStyle": {"color": cores[i % len(cores)]},
                 "areaStyle": {"color": cores[i % len(cores)], "opacity": 0.08}}
                for i, (nome, valores) in enumerate(grupos.items())
            ],
        }],
    }


# --------------------------------------------------------------------------
# Ponte (waterfall) do MRR: início -> novo -> expansão -> contração -> churn -> fim
# --------------------------------------------------------------------------
EIXO_BRL_JS = "function (v) { return 'R$ ' + (v / 1000).toLocaleString('pt-BR') + ' mil'; }"


def ponte_mrr(inicio: float, novo: float, expansao: float, contracao: float, churn: float, fim: float) -> dict:
    etapas = ["MRR jan", "Novos clientes", "Expansão", "Contração", "Churn", "MRR dez"]
    base, valor, cores = [], [], []
    nivel = inicio
    for nome, v in zip(etapas, [inicio, novo, expansao, -contracao, -churn, fim]):
        if nome in ("MRR jan", "MRR dez"):
            base.append(0); valor.append(round(v)); cores.append(CINZA if nome == "MRR jan" else AZUL)
            continue
        if v >= 0:
            base.append(round(nivel)); valor.append(round(v)); cores.append(VERDE_AGUA)
        else:
            base.append(round(nivel + v)); valor.append(round(-v)); cores.append(VERMELHO if nome == "Churn" else LARANJA)
        nivel += v
    rotulos = [_brl(inicio), "+" + _brl(novo), "+" + _brl(expansao), "−" + _brl(contracao), "−" + _brl(churn), _brl(fim)]
    return {
        "textStyle": FONTE,
        "tooltip": {**TOOLTIP, "trigger": "item", "formatter": "{b}: R$ {c}"},
        "grid": {"left": 8, "right": 8, "top": 30, "bottom": 8, "containLabel": True},
        "xAxis": {"type": "category", "data": etapas, "axisTick": {"show": False},
                  "axisLine": {"lineStyle": {"color": "#e7e7e7"}}, "axisLabel": {"color": TINTA_2}},
        "yAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#e7e7e7"}},
                  "axisLabel": {"color": TINTA_2, "formatter": _js(EIXO_BRL_JS, "R$ {value}")}},
        "series": [
            {"type": "bar", "stack": "ponte", "data": base, "silent": True,
             "itemStyle": {"color": "transparent"}, "tooltip": {"show": False}},
            {"type": "bar", "stack": "ponte", "barWidth": "52%",
             "data": [{"value": v, "itemStyle": {"color": c, "borderRadius": [4, 4, 0, 0]},
                       "label": {"show": True, "position": "top", "formatter": r, "color": TINTA, "fontSize": 12}}
                      for v, c, r in zip(valor, cores, rotulos)]},
        ],
    }


# --------------------------------------------------------------------------
# Funil da jornada de onboarding
# --------------------------------------------------------------------------
def funil_onboarding(etapas: list[tuple[str, int]]) -> dict:
    topo = max(etapas[0][1], 1)
    tons = ["#1757ac", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7"]
    return {
        "textStyle": FONTE,
        "tooltip": {**TOOLTIP, "trigger": "item", "formatter": "{b}: {c} clientes"},
        "series": [{
            "type": "funnel", "left": "8%", "width": "84%", "top": 8, "bottom": 8, "minSize": "28%",
            "sort": "descending", "gap": 3,
            "label": {"show": True, "position": "inside", "color": "#ffffff", "fontSize": 12,
                      "formatter": "{b}\n{c}"},
            "itemStyle": {"borderColor": "#fff", "borderWidth": 1},
            "data": [{"name": f"{nome} ({n / topo * 100:.0f}%)", "value": n,
                      "itemStyle": {"color": tons[i % len(tons)]},
                      "label": {"color": "#ffffff" if i < 3 else TINTA}}
                     for i, (nome, n) in enumerate(etapas)],
        }],
    }


# --------------------------------------------------------------------------
# Velocímetro do NPS (-100 a 100)
# --------------------------------------------------------------------------
def velocimetro_nps(valor: float, titulo: str = "NPS") -> dict:
    return {
        "series": [{
            "type": "gauge", "min": -100, "max": 100, "startAngle": 200, "endAngle": -20,
            "center": ["50%", "60%"], "radius": "92%", "splitNumber": 4,
            "axisLine": {"lineStyle": {"width": 16, "color": [
                [0.5, STATUS["Crítico"]],     # -100 a 0: ruim
                [0.75, STATUS["Atenção"]],    # 0 a 50: bom
                [1, STATUS["Saudável"]],      # 50 a 100: excelente
            ]}},
            "pointer": {"length": "58%", "width": 6, "itemStyle": {"color": TINTA}},
            "anchor": {"show": True, "size": 12, "itemStyle": {"color": TINTA}},
            "axisTick": {"show": False},
            "splitLine": {"length": 16, "lineStyle": {"color": "#fff", "width": 3}},
            "axisLabel": {"distance": 22, "color": TINTA_2, "fontSize": 11},
            "title": {"offsetCenter": [0, "36%"], "color": TINTA_2, "fontSize": 12},
            "detail": {"valueAnimation": True, "offsetCenter": [0, "62%"], "fontSize": 30, "fontWeight": 600,
                       "color": TINTA, "formatter": "{value}"},
            "data": [{"value": round(valor), "name": titulo}],
        }],
    }


# --------------------------------------------------------------------------
# Treemap da carteira: MRR por segmento > conta, cor = risco
# --------------------------------------------------------------------------
TOOLTIP_TREEMAP_JS = """
function (p) {
  var d = p.data || {};
  var mrr = 'R$ ' + Math.round(p.value).toLocaleString('pt-BR');
  if (d.risco === undefined) { return '<b>' + p.name + '</b><br/>MRR: ' + mrr; }
  return '<b>' + p.name + '</b><br/>MRR: ' + mrr + '<br/>Health: ' + d.health +
         ' · Risco ' + d.risco.toLowerCase() + '<br/>CSM: ' + d.csm;
}
"""


def treemap_carteira(df: pd.DataFrame) -> dict:
    filhos = []
    for seg, g in df.groupby("segmento"):
        filhos.append({
            "name": seg, "value": float(g["mrr"].sum()),
            "children": [
                {"name": r.cliente, "value": float(r.mrr),
                 "itemStyle": {"color": RISCO[r.risco_churn]},
                 "label": {"color": "#0b0b0b" if r.risco_churn == "Médio" else "#ffffff"},
                 "health": round(float(r.health_score)), "risco": r.risco_churn, "csm": r.csm_responsavel}
                for r in g.sort_values("mrr", ascending=False).itertuples()
            ],
        })
    return {
        "textStyle": FONTE,
        "tooltip": {**TOOLTIP, "formatter": _js(TOOLTIP_TREEMAP_JS, "{b}<br/>MRR: R$ {c}")},
        "series": [{
            "type": "treemap", "roam": False, "nodeClick": False, "top": 0, "left": 0, "right": 0,
            "bottom": 0, "data": filhos, "leafDepth": 2, "breadcrumb": {"show": False},
            "upperLabel": {"show": True, "height": 24, "color": TINTA, "fontWeight": 600},
            "label": {"show": True, "formatter": "{b}", "color": "#ffffff", "fontSize": 11, "overflow": "truncate"},
            "levels": [
                {"itemStyle": {"borderColor": "transparent", "borderWidth": 0, "gapWidth": 6}},
                {"itemStyle": {"borderColor": "#f7f8fa", "borderWidth": 2, "gapWidth": 2},
                 "upperLabel": {"show": True}},
            ],
        }],
    }
