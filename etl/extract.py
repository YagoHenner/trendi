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


def google_trends(termos: list[str], geo: str, gprop: str = "youtube", pausa: float = 5.0) -> pd.DataFrame:
    """Interesse relativo de qualquer número de termos, em lotes de 5 (limite do Trends).

    Cada lote repete o primeiro termo como âncora. Como o valor do Trends é relativo à consulta,
    os lotes são reescalados pela âncora para ficarem comparáveis entre si.
    """
    if len(termos) <= 5:
        return _trends_lote(termos, geo, gprop)
    ancora, resto = termos[0], termos[1:]
    partes, ref = [], None
    for i in range(0, len(resto), 4):
        lote = _trends_lote([ancora, *resto[i:i + 4]], geo, gprop).drop(columns="isPartial", errors="ignore")
        time.sleep(pausa)  # evita bloqueio por excesso de requisições
        if lote.empty or ancora not in lote:
            continue
        media = lote[ancora].mean()
        if ref is None:  # o primeiro lote é a referência e mantém a âncora
            ref = media
            partes.append(lote)
        elif media > 0:
            partes.append((lote * (ref / media)).drop(columns=ancora))
    return pd.concat(partes, axis=1) if partes else pd.DataFrame()


def _trends_lote(termos: list[str], geo: str, gprop: str = "youtube",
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
