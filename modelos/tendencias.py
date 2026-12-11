"""Modelo 'sobre o que falar': quais assuntos do segmento estão em alta."""
import pandas as pd


def em_alta(series: pd.DataFrame, plataforma: str, meses: int = 3) -> pd.DataFrame:
    """Compara a popularidade média dos últimos `meses` com a dos `meses` anteriores.

    series: tendencia, plataforma, periodo_ref, popularidade.
    """
    df = series[series["plataforma"] == plataforma]
    if df.empty:
        return pd.DataFrame(columns=["tendencia", "atual", "anterior", "crescimento_%"])
    periodos = sorted(df["periodo_ref"].unique())
    recentes, anteriores = periodos[-meses:], periodos[-2 * meses:-meses]
    atual = df[df["periodo_ref"].isin(recentes)].groupby("tendencia")["popularidade"].mean()
    antes = df[df["periodo_ref"].isin(anteriores)].groupby("tendencia")["popularidade"].mean()
    res = pd.DataFrame({"atual": atual, "anterior": antes}).dropna()
    res["crescimento_%"] = (res["atual"] - res["anterior"]) / res["anterior"].replace(0, pd.NA) * 100
    return (res.astype(float).round(1).sort_values("crescimento_%", ascending=False)
               .reset_index(names="tendencia"))
