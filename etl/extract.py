"""Extração: chama as APIs e devolve o dado bruto."""
import logging
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

log = logging.getLogger(__name__)
YT_URL = "https://www.googleapis.com/youtube/v3"


def youtube_videos(api_key: str, termo: str, max_resultados: int = 25, dias: int = 365) -> list[dict]:
    """Busca vídeos do termo no Brasil e devolve itens com snippet + statistics.

    Cota: search.list custa 100 unidades, videos.list 1 (limite diário padrão: 10.000).
    """
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
    busca = requests.get(f"{YT_URL}/search", timeout=30, params={
        "key": api_key, "q": termo, "part": "id", "type": "video", "maxResults": max_resultados,
        "regionCode": "BR", "relevanceLanguage": "pt", "publishedAfter": desde, "order": "relevance",
    })
    busca.raise_for_status()
    ids = [item["id"]["videoId"] for item in busca.json().get("items", [])]
    if not ids:
        return []
    videos = requests.get(f"{YT_URL}/videos", timeout=30, params={
        "key": api_key, "id": ",".join(ids), "part": "snippet,statistics",
    })
    videos.raise_for_status()
    return videos.json().get("items", [])


def google_trends(termos: list[str], geo: str, gprop: str = "youtube",
                  periodo: str = "today 12-m", tentativas: int = 3) -> pd.DataFrame:
    """Interesse relativo (0-100) dos termos ao longo do tempo. gprop='youtube' = buscas no YouTube.

    Usa pytrends (biblioteca não oficial): sujeita a bloqueio 429; por isso há novas tentativas.
    """
    from pytrends.request import TrendReq

    for tentativa in range(1, tentativas + 1):
        try:
            cliente = TrendReq(hl="pt-BR", tz=180)
            cliente.build_payload(termos[:5], timeframe=periodo, geo=geo, gprop=gprop)
            return cliente.interest_over_time()
        except Exception as erro:  # pytrends levanta tipos variados
            log.warning("Trends %s %s falhou (tentativa %d): %s", geo, termos, tentativa, erro)
            time.sleep(10 * tentativa)
    return pd.DataFrame()
