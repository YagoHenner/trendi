"""Transformação com pandas: limpa, padroniza e associa aos ids do banco."""
import pandas as pd


def trends_para_ocorrencias(bruto: pd.DataFrame, ids_tendencia: dict[str, int]) -> pd.DataFrame:
    """Série semanal do Trends (uma coluna por termo) -> média mensal em formato longo.

    Saída: id_tendencia, periodo_ref (1º dia do mês), popularidade (0..100).
    """
    if bruto.empty:
        return pd.DataFrame(columns=["id_tendencia", "periodo_ref", "popularidade"])
    df = bruto.drop(columns=["isPartial"], errors="ignore")
    mensal = df.resample("MS").mean()
    longo = (mensal.reset_index(names="periodo_ref")
                   .melt(id_vars="periodo_ref", var_name="termo", value_name="popularidade"))
    longo["id_tendencia"] = longo["termo"].map(ids_tendencia)
    longo["popularidade"] = longo["popularidade"].clip(0, 100).round(2)
    longo["periodo_ref"] = longo["periodo_ref"].dt.date
    return longo.dropna(subset=["id_tendencia", "popularidade"])[["id_tendencia", "periodo_ref", "popularidade"]]


def youtube_para_conteudos(itens: list[dict], id_tendencia: int) -> pd.DataFrame:
    """Itens da videos.list -> uma linha por vídeo com estatísticas numéricas."""
    colunas = ["id_externo", "titulo", "canal", "publicado_em",
               "visualizacoes", "curtidas", "comentarios", "id_tendencia"]
    if not itens:
        return pd.DataFrame(columns=colunas)
    df = pd.json_normalize(itens)
    df = df.rename(columns={
        "id": "id_externo", "snippet.title": "titulo", "snippet.channelTitle": "canal",
        "snippet.publishedAt": "publicado_em", "statistics.viewCount": "visualizacoes",
        "statistics.likeCount": "curtidas", "statistics.commentCount": "comentarios",
    })
    for col in ("visualizacoes", "curtidas", "comentarios"):
        # Canais podem ocultar curtidas/comentários: campo ausente vira 0.
        if col not in df:
            df[col] = 0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int64")
    df["publicado_em"] = pd.to_datetime(df["publicado_em"], utc=True)
    df["id_tendencia"] = id_tendencia
    df = df[df["visualizacoes"] > 0].drop_duplicates("id_externo")
    return df[colunas]
