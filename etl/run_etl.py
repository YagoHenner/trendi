"""Orquestrador do ETL (é este script que o cron dispara).

    python -m etl.run_etl            # PADRÃO: gera dados simulados (sem internet/chave)
    python -m etl.run_etl --real     # coleta real: Google Trends + YouTube Data API
"""
import argparse
import logging
import time
from pathlib import Path

import pandas as pd

from config import YOUTUBE_API_KEY
from etl import catalogo, demo, extract, load, transform
from dados.conexao import consultar

log = logging.getLogger("etl")
ADESAO_CSV = Path(__file__).resolve().parent.parent / "data" / "adesao.csv"


def _tendencias() -> pd.DataFrame:
    return consultar(
        "SELECT t.id, t.nome, s.nome AS segmento FROM tendencia t JOIN segmento s ON s.id = t.id_segmento"
    )


def etapa_demo() -> None:
    oc, ct = demo.gerar(_tendencias(), load.ids("plataforma"), load.ids("local", "codigo_geo"))
    id_origem = load.ids("origem")["Simulado"]
    oc["id_origem"] = ct["id_origem"] = id_origem
    log.info("Simulado: %d ocorrências, %d conteúdos", load.carregar_ocorrencias(oc), load.carregar_conteudos(ct))


def etapa_trends(pausa: float = 5.0) -> None:
    """Interesse de busca no YouTube por segmento e local (lotes de 5 termos com âncora)."""
    id_plat = load.ids("plataforma")[catalogo.PLATAFORMA_YOUTUBE]
    id_origem = load.ids("origem")["Google Trends"]
    tendencias = _tendencias()
    for geo, id_local in load.ids("local", "codigo_geo").items():
        for segmento, grupo in tendencias.groupby("segmento"):
            ids_tend = dict(zip(grupo["nome"], grupo["id"].astype(int)))
            bruto = extract.google_trends(list(ids_tend), geo)
            df = transform.trends_para_ocorrencias(bruto, ids_tend)
            df["id_plataforma"], df["id_local"], df["id_origem"] = id_plat, id_local, id_origem
            log.info("Trends %s/%s: %d linhas", geo, segmento, load.carregar_ocorrencias(df))
            time.sleep(pausa)  # evita bloqueio por excesso de requisições


def etapa_youtube() -> None:
    if not YOUTUBE_API_KEY:
        log.warning("YOUTUBE_API_KEY ausente no .env: etapa YouTube ignorada.")
        return
    id_plat = load.ids("plataforma")[catalogo.PLATAFORMA_YOUTUBE]
    id_origem = load.ids("origem")["YouTube Data API v3"]
    for tend in _tendencias().itertuples():
        try:
            itens = extract.youtube_videos(YOUTUBE_API_KEY, tend.nome)
        except Exception as erro:
            log.error("YouTube '%s' falhou: %s", tend.nome, erro)
            continue
        df = transform.youtube_para_conteudos(itens, int(tend.id))
        df["id_plataforma"], df["id_origem"] = id_plat, id_origem
        log.info("YouTube '%s': %d vídeos", tend.nome, load.carregar_conteudos(df))


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--real", action="store_true", help="chama as APIs em vez de gerar dados simulados")
    parser.add_argument("--sem-trends", action="store_true", help="com --real: pula o Google Trends")
    parser.add_argument("--sem-youtube", action="store_true", help="com --real: pula a YouTube Data API")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load.carregar_catalogo()
    log.info("Adesão: %d linhas de %s", load.carregar_adesao(ADESAO_CSV), ADESAO_CSV.name)

    if not args.real:
        etapa_demo()
    else:
        if not args.sem_trends:
            etapa_trends()
        if not args.sem_youtube:
            etapa_youtube()

    log.info("Relevância recalculada: %d linhas", load.recalcular_relevancia())


if __name__ == "__main__":
    main()
