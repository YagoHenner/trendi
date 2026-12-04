"""Modelo 'quando postar': engajamento por dia da semana e faixa de horário."""
import pandas as pd

DIAS_SEMANA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
FUSO = "America/Sao_Paulo"


def preparar(conteudos: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta engajamento_% , dia e hora (horário de Brasília) a cada conteúdo."""
    df = conteudos.copy()
    if df.empty:
        return df
    df["publicado_em"] = pd.to_datetime(df["publicado_em"], utc=True).dt.tz_convert(FUSO)
    df["engajamento_%"] = ((df["curtidas"] + df["comentarios"])
                           / df["visualizacoes"].where(df["visualizacoes"] > 0) * 100)
    df["dia"] = pd.Categorical(df["publicado_em"].dt.day_of_week.map(dict(enumerate(DIAS_SEMANA))),
                               categories=DIAS_SEMANA, ordered=True)
    df["hora"] = df["publicado_em"].dt.hour
    return df


def mapa(df: pd.DataFrame, faixa_horas: int = 3) -> pd.DataFrame:
    """Engajamento mediano por dia (linhas) x faixa de horário (colunas)."""
    df = df.dropna(subset=["engajamento_%"]).copy()
    df["faixa"] = (df["hora"] // faixa_horas * faixa_horas).map(lambda h: f"{h:02d}h-{h + faixa_horas:02d}h")
    return df.pivot_table(index="dia", columns="faixa", values="engajamento_%",
                          aggfunc="median", observed=False).round(2)


def melhor_janela(mapa_engajamento: pd.DataFrame) -> tuple[str, str, float] | None:
    """(dia, faixa, engajamento) da célula com maior engajamento mediano."""
    if not mapa_engajamento.notna().any().any():
        return None
    dia, faixa = mapa_engajamento.stack().idxmax()
    return dia, faixa, float(mapa_engajamento.loc[dia, faixa])
