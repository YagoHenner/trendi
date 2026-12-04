"""Testes da base de modelos (regras de decisão em pandas puro)."""
import numpy as np
import pandas as pd

from modelos import horarios, relevancia, tendencias


def _criterios(adesao, interesse, engajamento_taxa):
    return pd.DataFrame({
        "id_local": 1, "id_plataforma": [1, 2], "id_segmento": 1,
        "periodo_ref": pd.Timestamp("2026-01-01"), "plataforma": ["A", "B"],
        "adesao": adesao, "interesse": interesse, "engajamento_taxa": engajamento_taxa,
    })


def test_relevancia_media_ponderada():
    crit = _criterios([80, 20], [60, 40], [10.0, 5.0])  # engajamento 10% = nota 100; 5% = 50
    res = relevancia.calcular(crit, {"adesao": 1, "interesse": 1, "engajamento": 2})
    assert res["pontuacao"].tolist() == [85.0, 40.0]  # (80+60+2·100)/4 e (20+40+2·50)/4


def test_criterio_sem_dado_redistribui_peso():
    crit = _criterios([80, 80], [60, 60], [np.nan, np.nan])
    res = relevancia.calcular(crit, relevancia.PESOS_PADRAO)
    assert res["pontuacao"].tolist() == [70.0, 70.0]  # só adesão e interesse, pesos 0.4/0.4


def test_ranking_e_recomendacao():
    hist = pd.concat([
        _criterios([50, 50], [50, 50], [5.0, 5.0]).assign(pontuacao=[40.0, 60.0]),
        _criterios([50, 50], [50, 50], [5.0, 5.0]).assign(periodo_ref=pd.Timestamp("2026-02-01"),
                                                          pontuacao=[70.0, 55.0]),
    ])
    rk = relevancia.ranking(hist)
    assert rk["plataforma"].tolist() == ["A", "B"]
    assert rk["variacao"].tolist() == [30.0, -5.0]
    assert "Priorize **A**" in relevancia.recomendar(rk)


def test_tendencias_em_alta():
    meses = pd.date_range("2026-01-01", periods=4, freq="MS")
    series = pd.DataFrame({
        "tendencia": ["sobe"] * 4 + ["cai"] * 4, "plataforma": "YouTube",
        "periodo_ref": list(meses) * 2, "popularidade": [10, 10, 20, 20, 50, 50, 25, 25],
    })
    res = tendencias.em_alta(series, "YouTube", meses=2)
    assert res["tendencia"].tolist() == ["sobe", "cai"]
    assert res["crescimento_%"].tolist() == [100.0, -50.0]


def test_melhor_janela_de_postagem():
    conteudos = pd.DataFrame({
        "publicado_em": ["2026-03-07T23:00:00Z", "2026-03-09T13:00:00Z"],  # sáb 20h e seg 10h (Brasília)
        "visualizacoes": [1000, 1000], "curtidas": [90, 10], "comentarios": [10, 0],
    })
    mapa = horarios.mapa(horarios.preparar(conteudos))
    assert horarios.melhor_janela(mapa) == ("Sáb", "18h-21h", 10.0)
