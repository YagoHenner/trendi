"""Gerador de dados SIMULADOS para a apresentação funcionar sem chaves de API.

Os números seguem padrões plausíveis (afinidade segmento x plataforma, sazonalidade,
pico de engajamento à noite e no fim de semana), mas NÃO são medições reais:
tudo é gravado com a origem 'Simulado'.
"""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

# Afinidade (0..1) de cada segmento com cada plataforma.
AFINIDADE = {
    "Moda":        {"YouTube": .50, "Instagram": .95, "TikTok": .85, "Facebook": .40, "LinkedIn": .10},
    "Gastronomia": {"YouTube": .70, "Instagram": .85, "TikTok": .90, "Facebook": .55, "LinkedIn": .10},
    "Tecnologia":  {"YouTube": .95, "Instagram": .45, "TikTok": .60, "Facebook": .30, "LinkedIn": .70},
    "Fitness":     {"YouTube": .70, "Instagram": .90, "TikTok": .80, "Facebook": .35, "LinkedIn": .15},
    "Educação":    {"YouTube": .90, "Instagram": .50, "TikTok": .55, "Facebook": .45, "LinkedIn": .75},
}
# Taxa de engajamento típica (%) por plataforma.
ENGAJAMENTO_BASE = {"TikTok": 5.5, "Instagram": 4.0, "YouTube": 3.0, "LinkedIn": 2.2, "Facebook": 1.2}
FATOR_DIA = [0.92, 0.97, 1.0, 1.0, 1.05, 1.12, 1.10]  # seg..dom


def meses_recentes(n: int, hoje: date | None = None) -> list[date]:
    hoje = hoje or date.today()
    inicio = pd.Timestamp(hoje.year, hoje.month, 1) - pd.DateOffset(months=n - 1)
    return [d.date() for d in pd.date_range(inicio, periods=n, freq="MS")]


def _fator_hora(h: np.ndarray) -> np.ndarray:
    return (1 + 0.35 * np.exp(-((h - 20) ** 2) / 8) + 0.15 * np.exp(-((h - 12) ** 2) / 4)
            - 0.30 * (h < 6))


def gerar(tendencias: pd.DataFrame, plataformas: dict[str, int], locais: dict[str, int],
          meses: int = 12, posts_por_par: int = 36, seed: int = 42):
    """tendencias: colunas id, nome, segmento.  Devolve (ocorrencias, conteudos) em DataFrames."""
    rng = np.random.default_rng(seed)
    periodos = meses_recentes(meses)
    t = np.arange(meses)

    ocorrencias, conteudos = [], []
    agora = datetime.now(timezone.utc)
    inicio = datetime.combine(periodos[0], datetime.min.time(), timezone.utc)
    segundos = (agora - inicio).total_seconds()

    for tend in tendencias.itertuples():
        forca_termo = rng.uniform(0.45, 1.1)
        for plat, id_plat in plataformas.items():
            aff = AFINIDADE.get(tend.segmento, {}).get(plat, 0.5)
            inclinacao = rng.uniform(-2.5, 2.5)
            fase = rng.uniform(0, 2 * np.pi)
            for id_local in locais.values():
                fator_local = rng.uniform(0.85, 1.10)
                serie = ((25 + 60 * aff) * forca_termo * fator_local + inclinacao * (t - meses / 2)
                         + 6 * np.sin(2 * np.pi * t / 12 + fase) + rng.normal(0, 4, meses))
                for periodo, valor in zip(periodos, np.clip(serie, 0, 100)):
                    ocorrencias.append((tend.id, id_plat, id_local, periodo, round(float(valor), 2)))

            # Conteúdos: não dependem do local (como na API do YouTube).
            quando = [inicio + timedelta(seconds=float(s)) for s in rng.uniform(0, segundos, posts_por_par)]
            horas = np.array([q.astimezone(timezone(timedelta(hours=-3))).hour for q in quando])
            dias = np.array([q.astimezone(timezone(timedelta(hours=-3))).weekday() for q in quando])
            views = (rng.lognormal(9, 1.1, posts_por_par) * (0.5 + aff)).astype(int) + 50
            taxa = (ENGAJAMENTO_BASE.get(plat, 2.0) * (0.7 + 0.6 * aff) * _fator_hora(horas)
                    * np.take(FATOR_DIA, dias) * rng.lognormal(0, 0.25, posts_por_par)) / 100
            interacoes = (views * taxa).astype(int)
            comentarios = (interacoes * rng.uniform(0.05, 0.15, posts_por_par)).astype(int)
            for n in range(posts_por_par):
                conteudos.append((
                    f"demo-{id_plat}-{tend.id}-{n}", f"{tend.nome.capitalize()} · post {n + 1}",
                    f"Canal {chr(65 + n % 8)}", quando[n], int(views[n]),
                    int(interacoes[n] - comentarios[n]), int(comentarios[n]), tend.id, id_plat,
                ))

    oc = pd.DataFrame(ocorrencias, columns=["id_tendencia", "id_plataforma", "id_local", "periodo_ref", "popularidade"])
    ct = pd.DataFrame(conteudos, columns=["id_externo", "titulo", "canal", "publicado_em", "visualizacoes",
                                          "curtidas", "comentarios", "id_tendencia", "id_plataforma"])
    ct["publicado_em"] = pd.to_datetime(ct["publicado_em"], utc=True)
    return oc, ct
