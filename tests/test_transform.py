"""Testes da etapa de transformação do ETL."""
import pandas as pd

from etl import transform


def test_trends_vira_media_mensal():
    semanas = pd.date_range("2026-01-04", periods=8, freq="W-SUN")
    bruto = pd.DataFrame({"brechó": [10] * 4 + [30] * 4, "isPartial": False}, index=semanas)
    res = transform.trends_para_ocorrencias(bruto, {"brechó": 7})
    assert set(res.columns) == {"id_tendencia", "periodo_ref", "popularidade"}
    assert res["id_tendencia"].eq(7).all()
    assert res["popularidade"].between(0, 100).all()
    assert len(res) == 2  # janeiro e fevereiro


def test_youtube_sem_curtidas_vira_zero():
    itens = [{"id": "v1", "snippet": {"title": "T", "channelTitle": "C", "publishedAt": "2026-05-01T20:00:00Z"},
              "statistics": {"viewCount": "100"}}]
    res = transform.youtube_para_conteudos(itens, 3)
    assert res.loc[0, "curtidas"] == 0 and res.loc[0, "comentarios"] == 0
    assert res.loc[0, "visualizacoes"] == 100
