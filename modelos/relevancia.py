"""Regra de negócio central do SAD: a pontuação de relevância.

relevância (0..100) de uma plataforma para um segmento, num local e mês =
    média ponderada de três critérios, todos na escala 0..100:

    * adesao       - % da população do local que usa a plataforma
    * interesse    - popularidade média das tendências do segmento na plataforma
    * engajamento  - (curtidas + comentários) / visualizações, convertido para 0..100
                     (ENGAJAMENTO_REF % de engajamento ou mais = nota 100)

Critério sem dado é ignorado e os pesos dos demais são reescalados, para que uma
plataforma sem coleta de conteúdo (ex.: Instagram) não seja punida com zero.
"""
import numpy as np
import pandas as pd

CRITERIOS = ("adesao", "interesse", "engajamento")
PESOS_PADRAO = {"adesao": 0.4, "interesse": 0.4, "engajamento": 0.2}
ENGAJAMENTO_REF = 10.0  # % de engajamento que já vale nota máxima

CHAVES = ["id_local", "id_plataforma", "id_segmento", "periodo_ref"]


def _datas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["periodo_ref"] = pd.to_datetime(df["periodo_ref"])
    return df


def montar_criterios(adesao: pd.DataFrame, interesse: pd.DataFrame,
                     engajamento: pd.DataFrame, ids_segmento: list[int]) -> pd.DataFrame:
    """Cruza os três fatos numa tabela com uma linha por local/plataforma/segmento/mês."""
    adesao, interesse, engajamento = _datas(adesao), _datas(interesse), _datas(engajamento)
    interesse = interesse[interesse["id_segmento"].isin(ids_segmento)]
    engajamento = engajamento[engajamento["id_segmento"].isin(ids_segmento)]

    periodos = pd.concat([interesse["periodo_ref"], engajamento["periodo_ref"]]).drop_duplicates()
    if periodos.empty or adesao.empty:
        return pd.DataFrame(columns=CHAVES + ["adesao", "interesse", "engajamento_taxa"])

    # Toda plataforma com adesão conhecida no local entra, mesmo sem ocorrência.
    pares = adesao[["id_local", "id_plataforma"]].drop_duplicates()
    base = (pares.merge(pd.DataFrame({"id_segmento": ids_segmento}), how="cross")
                 .merge(pd.DataFrame({"periodo_ref": periodos}), how="cross"))
    base = pd.concat([base, interesse[CHAVES]]).drop_duplicates()

    base = base.merge(interesse, on=CHAVES, how="left")
    base = base.merge(engajamento, on=["id_plataforma", "id_segmento", "periodo_ref"], how="left")

    # Adesão é medida com menos frequência: usa a medição mais próxima do mês.
    base = pd.merge_asof(
        base.sort_values("periodo_ref"),
        adesao.sort_values("periodo_ref")[["id_local", "id_plataforma", "periodo_ref", "adesao"]],
        on="periodo_ref", by=["id_local", "id_plataforma"], direction="nearest",
    )
    return base


def calcular(criterios: pd.DataFrame, pesos: dict | None = None) -> pd.DataFrame:
    """Acrescenta as notas de cada critério e a coluna 'pontuacao' (0..100)."""
    pesos = pesos or PESOS_PADRAO
    df = criterios.copy()
    notas = pd.DataFrame({
        "adesao": df["adesao"],
        "interesse": df["interesse"],
        "engajamento": (df["engajamento_taxa"] / ENGAJAMENTO_REF * 100).clip(upper=100),
    }, index=df.index).astype(float)
    w = pd.Series(pesos, dtype=float).reindex(list(CRITERIOS)).fillna(0)

    soma = (notas.fillna(0) * w).sum(axis=1)
    peso_disponivel = (notas.notna() * w).sum(axis=1).replace(0, np.nan)

    df["nota_adesao"] = notas["adesao"]
    df["nota_interesse"] = notas["interesse"]
    df["nota_engajamento"] = notas["engajamento"]
    df["pontuacao"] = (soma / peso_disponivel).round(2)
    return df.dropna(subset=["pontuacao"])


def ranking(historico: pd.DataFrame) -> pd.DataFrame:
    """Plataformas ordenadas pela pontuação no mês mais recente com dados.

    A coluna 'variacao' traz a diferença de pontos em relação ao mês anterior (NaN se não houver).
    """
    if historico.empty:
        return historico
    periodos = sorted(historico["periodo_ref"].unique())
    ultimo = historico[historico["periodo_ref"] == periodos[-1]]
    if len(periodos) > 1:
        anterior = (historico[historico["periodo_ref"] == periodos[-2]]
                    .set_index("id_plataforma")["pontuacao"])
        ultimo = ultimo.assign(variacao=ultimo["pontuacao"] - ultimo["id_plataforma"].map(anterior))
    else:
        ultimo = ultimo.assign(variacao=float("nan"))
    return ultimo.sort_values("pontuacao", ascending=False).reset_index(drop=True)


def recomendar(ranking_atual: pd.DataFrame) -> str:
    """Traduz o ranking numa recomendação em texto."""
    if ranking_atual.empty:
        return "Sem dados suficientes para recomendar. Rode o ETL."
    top = ranking_atual.iloc[0]
    texto = f"Priorize **{top['plataforma']}** (relevância {top['pontuacao']:.0f}/100)"
    if len(ranking_atual) > 1:
        seg = ranking_atual.iloc[1]
        texto += f"; como segunda opção, **{seg['plataforma']}** ({seg['pontuacao']:.0f})"
    if len(ranking_atual) > 2:
        fraca = ranking_atual.iloc[-1]
        texto += f". Evite concentrar esforço em **{fraca['plataforma']}** ({fraca['pontuacao']:.0f})"
    return texto + "."
