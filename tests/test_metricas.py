import pandas as pd

from src import metricas as m


def test_nps():
    # 2 promotores, 1 neutro, 1 detrator -> 50% - 25% = 25
    assert m.nps(pd.Series([10, 9, 8, 3])) == 25


def test_csat_e_ces():
    assert m.csat(pd.Series([5, 4, 3, 2])) == 50
    assert m.ces(pd.Series([7, 5, None])) == 6


def test_nrr_grr():
    mrr = pd.DataFrame({
        "cliente_id": ["A", "B", "A", "B"],
        "mes": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-12-01", "2026-12-01"]),
        "mrr_inicio": [100.0, 100.0, 100.0, 100.0],
        "mrr": [100.0, 100.0, 150.0, 0.0],  # A expandiu 50, B cancelou
    })
    nrr, grr = m.nrr_grr_periodo(mrr)
    assert nrr == 75  # (150 + 0) / 200
    assert grr == 50  # (100 + 0) / 200


def test_base_simulada_consistente():
    dados = m.carregar_dados()
    clientes = dados["clientes"]
    assert len(clientes) == 100
    ativos = clientes[clientes["status"] == "Ativo"]
    assert ativos["health_score"].between(0, 100).all()
    assert ativos["risco_churn"].isin(["Baixo", "Médio", "Alto"]).all()
    # todo cliente com churn tem data e motivo
    churn = clientes[clientes["status"] == "Churn"]
    assert churn["data_churn"].notna().all() and churn["motivo_churn"].notna().all()
