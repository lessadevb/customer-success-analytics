"""
Cálculo dos indicadores de Customer Success.

Todas as funções recebem DataFrames já filtrados (pela sidebar da dashboard)
e devolvem números ou tabelas prontos para os gráficos. A lógica fica aqui,
separada da interface, para ser fácil de testar e de reaproveitar.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ARQUIVO_DADOS = Path(__file__).resolve().parents[1] / "data" / "base_customer_success.xlsx"


def carregar_dados(caminho: Path = ARQUIVO_DADOS) -> dict[str, pd.DataFrame]:
    abas = pd.read_excel(caminho, sheet_name=None)
    for nome, df in abas.items():
        for col in df.columns:
            if col.startswith("data") or col in {"mes", "proxima_renovacao"}:
                df[col] = pd.to_datetime(df[col], errors="coerce")
    return abas


def filtrar(dados: dict[str, pd.DataFrame], ids: set[str]) -> dict[str, pd.DataFrame]:
    """Mantém só os clientes selecionados em todas as tabelas."""
    return {k: (v[v["cliente_id"].isin(ids)] if "cliente_id" in v.columns else v) for k, v in dados.items()}


# --------------------------------------------------------------------------
# Receita e retenção
# --------------------------------------------------------------------------
def movimento_mrr(mrr: pd.DataFrame) -> pd.DataFrame:
    """MRR waterfall mensal: início, novo, expansão, contração, churn, fim."""
    g = mrr.groupby("mes")[["mrr_inicio", "novo", "expansao", "contracao", "churn", "mrr"]].sum()
    g["clientes_inicio"] = mrr[mrr["mrr_inicio"] > 0].groupby("mes")["cliente_id"].nunique()
    g["clientes_churn"] = mrr[mrr["movimento"] == "Churn"].groupby("mes")["cliente_id"].nunique()
    g["clientes_fim"] = mrr[mrr["mrr"] > 0].groupby("mes")["cliente_id"].nunique()
    g = g.fillna(0)
    base = g["mrr_inicio"].replace(0, np.nan)
    g["churn_logo_%"] = g["clientes_churn"] / g["clientes_inicio"].replace(0, np.nan) * 100
    g["churn_receita_%"] = g["churn"] / base * 100
    # NRR / GRR mensal: só sobre a receita que já existia no início do mês
    g["nrr_mensal_%"] = (g["mrr_inicio"] + g["expansao"] - g["contracao"] - g["churn"]) / base * 100
    g["grr_mensal_%"] = (g["mrr_inicio"] - g["contracao"] - g["churn"]) / base * 100
    return g.reset_index()


def nrr_grr_periodo(mrr: pd.DataFrame) -> tuple[float, float]:
    """
    NRR e GRR de 12 meses pela coorte de clientes pagantes em jan/2026:
    NRR = MRR atual dessa coorte (com expansões) / MRR inicial dela.
    GRR = mesma conta, mas a expansão não entra (teto de 100%).
    """
    inicio = mrr["mes"].min()
    coorte = mrr[(mrr["mes"] == inicio) & (mrr["mrr_inicio"] > 0)]
    if coorte.empty:
        return np.nan, np.nan
    mrr_inicial = coorte.set_index("cliente_id")["mrr_inicio"]
    ultimo = mrr[mrr["cliente_id"].isin(mrr_inicial.index)].sort_values("mes").groupby("cliente_id").tail(1)
    mrr_final = ultimo.set_index("cliente_id")["mrr"].reindex(mrr_inicial.index).fillna(0)
    nrr = mrr_final.sum() / mrr_inicial.sum() * 100
    grr = np.minimum(mrr_final, mrr_inicial).sum() / mrr_inicial.sum() * 100
    return nrr, grr


# --------------------------------------------------------------------------
# Voz do cliente
# --------------------------------------------------------------------------
def nps(notas: pd.Series) -> float:
    if notas.empty:
        return np.nan
    return ((notas >= 9).mean() - (notas <= 6).mean()) * 100


def csat(notas: pd.Series) -> float:
    """CSAT = % de avaliações 4 ou 5 (escala 1-5)."""
    notas = notas.dropna()
    return (notas >= 4).mean() * 100 if len(notas) else np.nan


def ces(notas: pd.Series) -> float:
    """CES = média da escala 1-7 ("foi fácil resolver?"; quanto maior, melhor)."""
    notas = notas.dropna()
    return notas.mean() if len(notas) else np.nan


def por_trimestre(df: pd.DataFrame, col_data: str) -> pd.Series:
    return df[col_data].dt.to_period("Q").astype(str).str.replace("2026", "", regex=False).str.strip()


def nps_trimestral(nps_df: pd.DataFrame) -> pd.DataFrame:
    d = nps_df.assign(trimestre=por_trimestre(nps_df, "data_resposta"))
    g = d.groupby("trimestre").agg(
        nps=("nota", nps),
        respostas=("nota", "size"),
        promotores=("categoria", lambda s: (s == "Promotor").mean() * 100),
        neutros=("categoria", lambda s: (s == "Neutro").mean() * 100),
        detratores=("categoria", lambda s: (s == "Detrator").mean() * 100),
    )
    return g.reset_index()


def suporte_trimestral(tickets: pd.DataFrame) -> pd.DataFrame:
    d = tickets.assign(trimestre=por_trimestre(tickets, "data_abertura"))
    return d.groupby("trimestre").agg(
        csat=("csat", csat), ces=("ces", ces), sla=("dentro_do_sla", lambda s: s.mean() * 100),
        tickets=("ticket_id", "size"), tempo_1a_resposta_h=("tempo_primeira_resposta_h", "median"),
    ).reset_index()


# --------------------------------------------------------------------------
# Carteira
# --------------------------------------------------------------------------
PLAYBOOKS = {
    "uso": "Agendar sessão de reativação e treinamento com os usuários inativos",
    "adocao": "Apresentar funcionalidades não adotadas ligadas ao objetivo do cliente",
    "nps": "Ligar para o decisor, entender a nota e montar plano de ação",
    "suporte": "Revisar chamados recentes e acompanhar a causa raiz com Produto",
    "financeiro": "Alinhar com o Financeiro e negociar a regularização",
    "relacionamento": "Fazer check-in / QBR com o sponsor da conta",
}


def acao_recomendada(linha: pd.Series) -> str:
    """Escolhe o playbook pelo componente do Health Score mais fraco."""
    comps = {k: linha[f"hs_{k}"] for k in PLAYBOOKS}
    pior = min(comps, key=comps.get)
    return PLAYBOOKS[pior]


def pior_componente(linha: pd.Series) -> str:
    nomes = {"uso": "Uso", "adocao": "Adoção", "nps": "NPS", "suporte": "Suporte",
             "financeiro": "Financeiro", "relacionamento": "Relacionamento"}
    comps = {k: linha[f"hs_{k}"] for k in nomes}
    return nomes[min(comps, key=comps.get)]
