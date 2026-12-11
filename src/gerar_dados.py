"""
Gera a base SIMULADA de 100 clientes de uma plataforma SaaS B2B fictícia
para agências de turismo e salva em data/base_customer_success.xlsx.

Nenhum dado é real: nomes de empresas, CSMs, notas e comentários são
gerados aleatoriamente (seed fixa para o resultado ser reproduzível).

Uso:
    python src/gerar_dados.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CLIENTES = 100
PERIODO = pd.date_range("2026-01-01", "2026-12-01", freq="MS")  # 12 meses
DATA_REFERENCIA = pd.Timestamp("2026-12-31")
SAIDA = Path(__file__).resolve().parents[1] / "data" / "base_customer_success.xlsx"

rng = np.random.default_rng(SEED)

# --------------------------------------------------------------------------
# Catálogos
# --------------------------------------------------------------------------
PLANOS = {
    # plano: (mensalidade base R$, usuários incluídos, peso no sorteio)
    "Starter": (290, 3, 0.45),
    "Pro": (590, 8, 0.38),
    "Business": (1190, 20, 0.17),
}
ORDEM_PLANOS = ["Starter", "Pro", "Business"]
SEGMENTO_POR_PLANO = {"Starter": "Pequena agência", "Pro": "Média agência", "Business": "Grande agência"}
CSMS = ["Ana Ribeiro", "Carlos Mendes", "Juliana Prado", "Rafael Souza"]
UFS = ["RJ", "SP", "MG", "BA", "PR", "SC", "RS", "PE", "CE", "DF", "GO", "ES"]
PESOS_UF = np.array([18, 22, 10, 8, 7, 7, 6, 6, 5, 5, 3, 3], dtype=float)
FEATURES = [
    "Cotação online",
    "Emissão de vouchers",
    "Gestão de reservas",
    "Financeiro",
    "CRM de passageiros",
    "Portal do cliente",
    "Relatórios",
    "Integração com fornecedores",
]
MOTIVOS_CHURN = [
    "Baixa adoção do produto",
    "Preço / orçamento",
    "Migrou para concorrente",
    "Encerrou as atividades",
    "Falta de funcionalidade",
    "Problemas de suporte",
]
CANAIS = ["WhatsApp", "Chat", "E-mail", "Videochamada"]
CATEGORIAS_TICKET = ["Dúvida de uso", "Bug / erro", "Financeiro", "Integração", "Solicitação de melhoria", "Treinamento"]
SLA_PRIMEIRA_RESPOSTA_H = {"Alta": 1, "Média": 4, "Baixa": 8}
TEMAS_NPS = {
    "Promotor": ["Facilidade de uso", "Atendimento do CS", "Ganho de produtividade", "Emissão de vouchers"],
    "Neutro": ["Preço", "Curva de aprendizado", "Relatórios limitados", "Integrações"],
    "Detrator": ["Instabilidade", "Tempo de resposta do suporte", "Falta de funcionalidade", "Preço"],
}

PREFIXOS = ["Rota", "Horizonte", "Atlântica", "Brisa", "Caminhos", "Destino", "Mundo", "Trilha", "Viaje",
            "Litoral", "Sol", "Aurora", "Bússola", "Mapa", "Estrela", "Oásis", "Maré", "Vento", "Serra", "Ilha"]
SUFIXOS = ["Turismo", "Viagens", "Travel", "Tour", "Expedições", "Experiências", "Turismo & Eventos"]


def nomes_ficticios(n: int) -> list[str]:
    combos = [f"{p} {s}" for p in PREFIXOS for s in SUFIXOS]
    escolhidos = rng.choice(combos, size=n, replace=False)
    return [str(c) for c in escolhidos]


def clip(x, lo, hi):
    return np.minimum(np.maximum(x, lo), hi)


# --------------------------------------------------------------------------
# 1. Cadastro base
# --------------------------------------------------------------------------
def gerar_cadastro() -> pd.DataFrame:
    ids = [f"CLI-{i:04d}" for i in range(1, N_CLIENTES + 1)]
    planos = rng.choice(ORDEM_PLANOS, size=N_CLIENTES, p=[v[2] for v in PLANOS.values()])

    # ~50 clientes já existiam antes de 2026; o restante entra ao longo do ano
    n_legado = 50
    inicio_legado = pd.to_datetime(
        rng.integers(pd.Timestamp("2024-03-01").value // 10**9, pd.Timestamp("2025-12-20").value // 10**9, n_legado),
        unit="s",
    )
    # novos clientes: entrada mais concentrada no 2º semestre (crescimento da base)
    pesos_mes = np.linspace(0.6, 1.6, 12)
    meses_novos = rng.choice(PERIODO, size=N_CLIENTES - n_legado, p=pesos_mes / pesos_mes.sum())
    inicio_novos = [pd.Timestamp(m) + pd.Timedelta(days=int(rng.integers(0, 27))) for m in meses_novos]
    datas_inicio = list(inicio_legado.normalize()) + inicio_novos
    ordem = np.argsort(datas_inicio)
    datas_inicio = [datas_inicio[i] for i in ordem]

    df = pd.DataFrame(
        {
            "cliente_id": ids,
            "cliente": nomes_ficticios(N_CLIENTES),
            "plano": planos,
            "segmento": [SEGMENTO_POR_PLANO[p] for p in planos],
            "modelo_atendimento": ["Mid-Touch" if p != "Starter" else "Low-Touch" for p in planos],
            "csm_responsavel": rng.choice(CSMS, size=N_CLIENTES),
            "uf": rng.choice(UFS, size=N_CLIENTES, p=PESOS_UF / PESOS_UF.sum()),
            "tipo_contrato": rng.choice(["Mensal", "Anual"], size=N_CLIENTES, p=[0.6, 0.4]),
            "data_inicio": datas_inicio,
        }
    )
    # Time to First Value: cai ao longo do tempo (onboarding foi sendo melhorado)
    progresso = (df["data_inicio"] - pd.Timestamp("2025-06-01")).dt.days / 560
    mediana_ttfv = 22 - 14 * clip(progresso.to_numpy(), 0, 1)
    df["dias_ate_primeiro_valor"] = clip(np.round(rng.lognormal(np.log(mediana_ttfv), 0.45)), 2, 75).astype(int)
    df["data_onboarding_concluido"] = df["data_inicio"] + pd.to_timedelta(
        df["dias_ate_primeiro_valor"] + rng.integers(0, 6, N_CLIENTES), unit="D"
    )
    return df


# --------------------------------------------------------------------------
# 2. Simulação mês a mês (saúde latente -> uso, MRR, churn)
# --------------------------------------------------------------------------
# Quantos clientes cancelam em cada mês de 2026. A curva cai ao longo do ano
# para simular o efeito de um programa de CS (onboarding + playbooks de risco).
CHURNS_POR_MES = [2, 2, 2, 1, 1, 1, 1, 1, 0, 1, 0, 0]


def simular(cad: pd.DataFrame):
    linhas_mrr, linhas_uso = [], []
    churn_info: dict[str, tuple[pd.Timestamp, str]] = {}

    # estado inicial de cada conta
    estado = {}
    for _, c in cad.iterrows():
        plano_idx = ORDEM_PLANOS.index(c["plano"])
        preco, incl, _ = PLANOS[c["plano"]]
        usuarios = int(incl + rng.integers(0, max(2, incl // 2)))
        saude = float(clip(rng.normal(64, 13), 30, 95))
        if c["dias_ate_primeiro_valor"] > 30:
            saude -= 12  # onboarding lento costuma gerar contas frágeis
        estado[c["cliente_id"]] = dict(
            c=c, plano_idx=plano_idx, usuarios=usuarios,
            mrr=float(preco + max(0, usuarios - incl) * 39), saude=saude, atraso=0,
            # ~12% das contas sofre uma queda de saúde no 2º semestre (troca de
            # sponsor, problema de integração...) -> alimenta a carteira em risco
            choque_mes=int(rng.integers(6, 12)) if rng.random() < 0.09 else None,
        )

    for t, mes in enumerate(PERIODO):
        fim_mes = mes + pd.offsets.MonthEnd(0)
        ativos_mes = [cid for cid, e in estado.items() if e["c"]["data_inicio"] <= fim_mes and cid not in churn_info]

        # 1) evolução da saúde latente
        for cid in ativos_mes:
            e = estado[cid]
            c = e["c"]
            meses_casa = (mes.year - c["data_inicio"].year) * 12 + (mes.month - c["data_inicio"].month)
            drift = 0.15 + 0.07 * t - (1.5 if c["dias_ate_primeiro_valor"] > 30 and meses_casa < 4 else 0)
            if e["choque_mes"] is not None and t >= e["choque_mes"]:
                drift -= 5.5
            e["saude"] = float(clip(e["saude"] + drift + rng.normal(0, 4.5), 5, 99))
            e["meses_casa"] = meses_casa
            e["novo"] = c["data_inicio"] >= mes

        # 2) churn: sorteio ponderado pela saúde (contas fracas saem primeiro)
        elegiveis = [cid for cid in ativos_mes if not estado[cid]["novo"]]
        k = min(CHURNS_POR_MES[t], len(elegiveis))
        if k:
            pesos = []
            for cid in elegiveis:
                e = estado[cid]
                w = np.exp(-(e["saude"] - 50) / 7)
                if e["c"]["tipo_contrato"] == "Anual" and e["meses_casa"] % 12 != 0:
                    w *= 0.1  # contrato anual raramente sai fora da renovação
                # contas menores têm mais churn (menos usuários, menos dependência)
                w *= {0: 1.8, 1: 0.9, 2: 0.4}[e["plano_idx"]]
                pesos.append(w)
            pesos = np.array(pesos) / np.sum(pesos)
            for cid in rng.choice(elegiveis, size=k, replace=False, p=pesos):
                e = estado[cid]
                motivo = (
                    rng.choice(["Baixa adoção do produto", "Falta de funcionalidade", "Problemas de suporte"], p=[0.55, 0.25, 0.20])
                    if e["saude"] < 45 else rng.choice(MOTIVOS_CHURN, p=[0.2, 0.3, 0.2, 0.15, 0.1, 0.05])
                )
                churn_info[cid] = (fim_mes - pd.Timedelta(days=int(rng.integers(0, 25))), str(motivo))
                linhas_mrr.append(dict(cliente_id=cid, mes=mes, mrr_inicio=e["mrr"], mrr=0.0, novo=0.0,
                                       expansao=0.0, contracao=0.0, churn=e["mrr"], movimento="Churn"))

        # 3) receita e uso de quem continua
        for cid in ativos_mes:
            if cid in churn_info:
                continue
            e = estado[cid]
            c = e["c"]
            saude = e["saude"]
            mrr_inicio = e["mrr"]
            movimento = "Novo" if e["novo"] else "Estável"
            if not e["novo"]:
                if saude > 64 and rng.random() < 0.15:
                    if e["plano_idx"] < 2 and rng.random() < 0.35:
                        e["plano_idx"] += 1
                        preco_n, incl_n, _ = PLANOS[ORDEM_PLANOS[e["plano_idx"]]]
                        e["usuarios"] = max(e["usuarios"], incl_n)
                        e["mrr"] = float(preco_n + max(0, e["usuarios"] - incl_n) * 39)
                        movimento = "Upgrade de plano"
                    else:
                        add = int(rng.integers(1, 4))
                        e["usuarios"] += add
                        e["mrr"] += 39 * add
                        movimento = "Expansão (usuários)"
                elif saude < 50 and rng.random() < 0.12 and e["usuarios"] > 2:
                    rem = int(rng.integers(1, 3))
                    e["usuarios"] -= rem
                    e["mrr"] = max(PLANOS[ORDEM_PLANOS[e["plano_idx"]]][0], e["mrr"] - 39 * rem)
                    movimento = "Contração"
            delta = e["mrr"] - mrr_inicio
            linhas_mrr.append(dict(
                cliente_id=cid, mes=mes, mrr_inicio=0.0 if e["novo"] else mrr_inicio, mrr=e["mrr"],
                novo=e["mrr"] if e["novo"] else 0.0,
                expansao=0.0 if e["novo"] else max(delta, 0.0),
                contracao=0.0 if e["novo"] else -min(delta, 0.0),
                churn=0.0, movimento=movimento,
            ))

            s = saude / 100
            usuarios = e["usuarios"]
            ativos = int(clip(round(usuarios * clip(rng.normal(0.2 + 0.8 * s, 0.07), 0.05, 1)), 0, usuarios))
            if e["novo"]:
                ativos = max(1, ativos // 2)
            features = int(clip(round(0.5 + 7.5 * s ** 1.4 + rng.normal(0, 0.6) + min(e["meses_casa"], 6) * 0.1), 1, 8))
            logins = int(rng.poisson(max(ativos, 0) * (8 + 14 * s)))
            reservas = int(rng.poisson(max(ativos, 0) * (3 + 9 * s)))
            if s < 0.45 and rng.random() < 0.45:
                e["atraso"] = int(rng.integers(5, 40))
            elif rng.random() < 0.7:
                e["atraso"] = 0
            base_contato = 40 - 28 * s if c["modelo_atendimento"] == "Mid-Touch" else 60 - 35 * s
            contato = int(clip(rng.normal(base_contato, 7), 1, 120))
            linhas_uso.append(dict(
                cliente_id=cid, mes=mes, usuarios_contratados=usuarios, usuarios_ativos=ativos, logins=logins,
                reservas_criadas=reservas, features_adotadas=features, dias_atraso_pagamento=e["atraso"],
                dias_desde_ultimo_contato_cs=contato, _saude_latente=round(saude, 1),
            ))

    mrr_df = pd.DataFrame(linhas_mrr).sort_values(["cliente_id", "mes"]).reset_index(drop=True)
    uso_df = pd.DataFrame(linhas_uso).sort_values(["cliente_id", "mes"]).reset_index(drop=True)
    return mrr_df, uso_df, churn_info


# --------------------------------------------------------------------------
# 3. NPS e tickets (CSAT / CES / SLA)
# --------------------------------------------------------------------------
def gerar_nps(uso: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for _, u in uso.iterrows():
        if rng.random() > 0.38:
            continue
        s = u["_saude_latente"] / 100
        t = u["mes"].month - 1  # melhoria contínua da experiência ao longo do ano
        nota = int(clip(round(rng.normal(2.6 + 6.8 * s + 0.12 * t, 1.4)), 0, 10))
        cat = "Promotor" if nota >= 9 else "Neutro" if nota >= 7 else "Detrator"
        linhas.append(
            dict(
                cliente_id=u["cliente_id"],
                data_resposta=u["mes"] + pd.Timedelta(days=int(rng.integers(0, 27))),
                nota=nota, categoria=cat, tema_principal=str(rng.choice(TEMAS_NPS[cat])),
            )
        )
    df = pd.DataFrame(linhas).sort_values("data_resposta").reset_index(drop=True)
    df.insert(0, "resposta_id", [f"NPS-{i:05d}" for i in range(1, len(df) + 1)])
    return df


def gerar_tickets(uso: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    meses = {m: i for i, m in enumerate(PERIODO)}
    for _, u in uso.iterrows():
        s = u["_saude_latente"] / 100
        t = meses[u["mes"]]
        n = rng.poisson(0.9 + 2.2 * (1 - s) + u["usuarios_ativos"] * 0.08)
        for _ in range(n):
            prioridade = str(rng.choice(["Alta", "Média", "Baixa"], p=[0.18, 0.5, 0.32]))
            sla = SLA_PRIMEIRA_RESPOSTA_H[prioridade]
            # tempo de 1ª resposta melhora ao longo do ano
            fator = 1.15 - 0.045 * t
            primeira = float(round(rng.lognormal(np.log(sla * 0.45 * fator), 0.6), 2))
            resolucao = float(round(primeira + rng.lognormal(np.log(6 + 20 * (1 - s)), 0.7), 1))
            csat = int(clip(round(rng.normal(2.2 + 2.6 * s + 0.035 * t - (0.6 if primeira > sla else 0), 0.75)), 1, 5))
            ces = int(clip(round(rng.normal(2.8 + 3.6 * s + 0.04 * t - (0.5 if resolucao > 48 else 0), 0.9)), 1, 7))
            linhas.append(
                dict(
                    cliente_id=u["cliente_id"],
                    data_abertura=u["mes"] + pd.Timedelta(days=int(rng.integers(0, 27)), hours=int(rng.integers(8, 19))),
                    canal=str(rng.choice(CANAIS, p=[0.42, 0.28, 0.18, 0.12])),
                    categoria=str(rng.choice(CATEGORIAS_TICKET, p=[0.34, 0.18, 0.12, 0.12, 0.12, 0.12])),
                    prioridade=prioridade,
                    sla_primeira_resposta_h=sla,
                    tempo_primeira_resposta_h=primeira,
                    tempo_resolucao_h=resolucao,
                    dentro_do_sla=primeira <= sla,
                    csat=csat if rng.random() < 0.7 else np.nan,  # nem todo ticket é avaliado
                    ces=ces if rng.random() < 0.55 else np.nan,
                )
            )
    df = pd.DataFrame(linhas).sort_values("data_abertura").reset_index(drop=True)
    df.insert(0, "ticket_id", [f"TCK-{i:05d}" for i in range(1, len(df) + 1)])
    return df


# --------------------------------------------------------------------------
# 4. Health Score (metodologia transparente, calculada a partir dos dados)
# --------------------------------------------------------------------------
PESOS_HEALTH = {
    "hs_uso": 0.30,          # % de usuários ativos sobre contratados
    "hs_adocao": 0.20,       # features adotadas / 8
    "hs_nps": 0.15,          # última nota NPS (0-10) -> 0-100
    "hs_suporte": 0.15,      # CSAT médio dos tickets e volume de tickets
    "hs_financeiro": 0.10,   # dias de atraso no pagamento
    "hs_relacionamento": 0.10,  # dias desde o último contato com o CS
}


def calcular_health(uso: pd.DataFrame, nps: pd.DataFrame, tickets: pd.DataFrame) -> pd.DataFrame:
    u = uso.copy()
    u["hs_uso"] = clip(u["usuarios_ativos"] / u["usuarios_contratados"].clip(lower=1) * 100, 0, 100)
    u["hs_adocao"] = u["features_adotadas"] / len(FEATURES) * 100

    # NPS: última nota conhecida até o mês (neutro = 60 quando nunca respondeu)
    n = nps.assign(mes=nps["data_resposta"].dt.to_period("M").dt.to_timestamp())
    n = n.groupby(["cliente_id", "mes"])["nota"].last().reset_index()
    u = u.merge(n, on=["cliente_id", "mes"], how="left")
    u["nota"] = u.groupby("cliente_id")["nota"].ffill()
    u["hs_nps"] = (u["nota"] * 10).fillna(60)

    # Suporte: CSAT médio dos últimos 3 meses e penalidade por volume
    tk = tickets.assign(mes=tickets["data_abertura"].dt.to_period("M").dt.to_timestamp())
    tk = tk.groupby(["cliente_id", "mes"]).agg(csat_mes=("csat", "mean"), tickets_mes=("ticket_id", "count")).reset_index()
    u = u.merge(tk, on=["cliente_id", "mes"], how="left")
    u["tickets_mes"] = u["tickets_mes"].fillna(0)
    u = u.sort_values(["cliente_id", "mes"])
    csat_3m = u.groupby("cliente_id")["csat_mes"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    u["hs_suporte"] = clip((csat_3m.fillna(4) - 1) / 4 * 100 - np.maximum(u["tickets_mes"] - 3, 0) * 6, 0, 100)

    u["hs_financeiro"] = clip(100 - u["dias_atraso_pagamento"] * 2.5, 0, 100)
    u["hs_relacionamento"] = clip(100 - (u["dias_desde_ultimo_contato_cs"] - 15) * 1.4, 0, 100)

    u["health_score"] = sum(u[k] * w for k, w in PESOS_HEALTH.items()).round(1)
    for k in PESOS_HEALTH:
        u[k] = u[k].round(1)
    u["faixa_health"] = pd.cut(u["health_score"], [-1, 49.99, 69.99, 101], labels=["Crítico", "Atenção", "Saudável"]).astype(str)
    return u.drop(columns=["nota", "csat_mes", "_saude_latente"]).rename(columns={"tickets_mes": "tickets_no_mes"})


# --------------------------------------------------------------------------
# 5. Visão consolidada por cliente
# --------------------------------------------------------------------------
def consolidar(cad, mrr, uso_hs, nps, tickets, churn_info) -> pd.DataFrame:
    df = cad.copy()
    df["status"] = np.where(df["cliente_id"].isin(churn_info), "Churn", "Ativo")
    df["data_churn"] = df["cliente_id"].map(lambda c: churn_info.get(c, (pd.NaT, None))[0])
    df["motivo_churn"] = df["cliente_id"].map(lambda c: churn_info.get(c, (None, None))[1])

    ult = uso_hs.sort_values("mes").groupby("cliente_id").tail(1).set_index("cliente_id")
    mrr_atual = mrr.sort_values("mes").groupby("cliente_id").tail(1).set_index("cliente_id")
    # MRR do último mês ativo (para churn, o valor perdido)
    df["mrr"] = df["cliente_id"].map(mrr_atual["mrr"])
    df["mrr_perdido"] = df["cliente_id"].map(mrr_atual["churn"]).where(df["status"] == "Churn", 0.0)
    df["plano_atual"] = df["cliente_id"].map(
        lambda c: next(p for p in ORDEM_PLANOS[::-1] if df.loc[df.cliente_id == c, "mrr"].iloc[0] >= PLANOS[p][0])
        if df.loc[df.cliente_id == c, "status"].iloc[0] == "Ativo" else df.loc[df.cliente_id == c, "plano"].iloc[0]
    )
    for col in ["usuarios_contratados", "usuarios_ativos", "features_adotadas", "health_score", "faixa_health",
                "hs_uso", "hs_adocao", "hs_nps", "hs_suporte", "hs_financeiro", "hs_relacionamento",
                "dias_atraso_pagamento", "dias_desde_ultimo_contato_cs"]:
        df[col] = df["cliente_id"].map(ult[col])

    # tendência do health: diferença vs. 3 meses antes
    hs3 = uso_hs.sort_values("mes").groupby("cliente_id")["health_score"].apply(
        lambda s: s.iloc[-1] - s.iloc[max(0, len(s) - 4)]
    )
    df["tendencia_health_3m"] = df["cliente_id"].map(hs3).round(1)

    ultimo_nps = nps.sort_values("data_resposta").groupby("cliente_id")["nota"].last()
    df["ultima_nota_nps"] = df["cliente_id"].map(ultimo_nps)
    tk = tickets.groupby("cliente_id").agg(csat_medio=("csat", "mean"), ces_medio=("ces", "mean"),
                                           total_tickets=("ticket_id", "count"))
    df = df.join(tk.round(2), on="cliente_id")

    df["ativado_em_14_dias"] = df["dias_ate_primeiro_valor"] <= 14
    # próxima renovação
    def proxima_renovacao(r):
        if r["status"] == "Churn":
            return pd.NaT
        if r["tipo_contrato"] == "Mensal":
            return (DATA_REFERENCIA + pd.offsets.MonthBegin(1)).replace(day=min(r["data_inicio"].day, 28))
        d = r["data_inicio"]
        while d <= DATA_REFERENCIA:
            d = d + pd.DateOffset(years=1)
        return d
    df["proxima_renovacao"] = df.apply(proxima_renovacao, axis=1)

    def risco(r):
        if r["status"] == "Churn":
            return None
        renov_prox = r["tipo_contrato"] == "Anual" and (r["proxima_renovacao"] - DATA_REFERENCIA).days <= 90
        if r["health_score"] < 50 or (r["health_score"] < 60 and (renov_prox or r["tendencia_health_3m"] <= -10)):
            return "Alto"
        if r["health_score"] < 70 or r["tendencia_health_3m"] <= -10 or (r["ultima_nota_nps"] or 10) <= 6:
            return "Médio"
        return "Baixo"
    df["risco_churn"] = df.apply(risco, axis=1)

    df["oportunidade_expansao"] = (df["status"] == "Ativo") & (df["health_score"] >= 75) & (
        df["usuarios_ativos"] / df["usuarios_contratados"] >= 0.85)
    return df


def dicionario() -> pd.DataFrame:
    linhas = [
        ("clientes", "Uma linha por cliente com a visão mais recente (cadastro, MRR, health, risco)."),
        ("mrr_mensal", "Movimentação de receita por cliente e mês: novo, expansão, contração e churn."),
        ("uso_health_mensal", "Uso do produto e Health Score (com os 6 componentes) por cliente e mês."),
        ("nps", "Respostas da pesquisa de NPS (nota 0-10, categoria e tema principal do comentário)."),
        ("tickets", "Chamados de suporte com canal, SLA de 1ª resposta, CSAT (1-5) e CES (1-7)."),
        ("", ""),
        ("Health Score", "Uso 30% + Adoção 20% + NPS 15% + Suporte 15% + Financeiro 10% + Relacionamento 10%."),
        ("Faixas", "Saudável >= 70 | Atenção 50-69 | Crítico < 50."),
        ("Risco de churn", "Alto: health < 50, ou < 60 com renovação anual em 90 dias ou queda >= 10 pts em 3 meses. "
                           "Médio: health < 70, queda >= 10 pts ou último NPS detrator. Baixo: demais."),
        ("Aviso", "Todos os dados são SIMULADOS (seed 42). Nenhuma empresa, pessoa ou número é real."),
    ]
    return pd.DataFrame(linhas, columns=["aba / conceito", "descrição"])


def main():
    cad = gerar_cadastro()
    mrr, uso, churn_info = simular(cad)
    nps = gerar_nps(uso)
    tickets = gerar_tickets(uso)
    uso_hs = calcular_health(uso, nps, tickets)
    clientes = consolidar(cad, mrr, uso_hs, nps, tickets, churn_info)

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(SAIDA, engine="openpyxl", datetime_format="yyyy-mm-dd", date_format="yyyy-mm-dd") as xw:
        dicionario().to_excel(xw, sheet_name="leia_me", index=False)
        clientes.to_excel(xw, sheet_name="clientes", index=False)
        mrr.to_excel(xw, sheet_name="mrr_mensal", index=False)
        uso_hs.to_excel(xw, sheet_name="uso_health_mensal", index=False)
        nps.to_excel(xw, sheet_name="nps", index=False)
        tickets.to_excel(xw, sheet_name="tickets", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                largura = max(len(str(c.value)) if c.value is not None else 0 for c in col[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, largura + 2), 60)

    ativos = (clientes.status == "Ativo").sum()
    print(f"OK -> {SAIDA}")
    print(f"Clientes: {len(clientes)} | ativos: {ativos} | churn no ano: {len(churn_info)}")
    print(f"NPS: {len(nps)} respostas | tickets: {len(tickets)}")


if __name__ == "__main__":
    main()
