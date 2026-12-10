"""Elementos compartilhados entre as páginas: contexto do gestor na barra lateral."""
import base64
from pathlib import Path

import pandas as pd
import streamlit as st

from interface import cache
from modelos import plano, relevancia

# Identidade visual: cores tiradas de assets/logo.png (as mesmas de .streamlit/config.toml).
ASSETS = Path(__file__).resolve().parent.parent / "assets"
LOGO = str(ASSETS / "logo.png")
ICONE = str(ASSETS / "icone.png")

COR_FUNDO = "#0D1F3C"      # azul-marinho do logo
COR_CARD = "#1B2C48"
COR_TEAL = "#2AC3B8"       # pino do logo
COR_LARANJA = "#F1A25C"    # ponto do gráfico no pino
COR_DESTAQUE = COR_LARANJA  # opção recomendada / em queda
COR_BASE = COR_TEAL         # demais opções / em alta

# Cada plataforma tem sempre a mesma cor em todos os gráficos.
CORES_PLATAFORMA = {
    "YouTube": "#2AC3B8", "Instagram": "#F1A25C", "TikTok": "#7FA6E0",
    "Facebook": "#E4E8EF", "LinkedIn": "#B58BE0",
}
ESCALA_CALOR = [[0, COR_CARD], [1, COR_TEAL]]
PREMIOS = ["🏆", "🥈", "🥉"]  # 1º, 2º e 3º lugares do ranking


def _svg_data_uri(caminho: Path) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(caminho.read_bytes()).decode()


# Ícone de cada plataforma (assets/plataformas/<nome>.svg) como data URI,
# para usar em rótulos Markdown, tabelas e imagens do Plotly.
ICONES_PLATAFORMA = {
    nome: _svg_data_uri(ASSETS / "plataformas" / f"{nome.lower()}.svg")
    for nome in CORES_PLATAFORMA
}


def barra_lateral() -> None:
    """Mostra o perfil ativo e permite trocar local/segmento sem cadastro."""
    try:
        locais, segmentos = cache.locais_e_segmentos()
    except Exception as erro:  # banco fora do ar ou esquema não criado
        st.error(f"Não consegui acessar o banco: {erro}")
        st.info("Suba o Postgres e rode `python -m scripts.init_db`, "
                "ou rode sem banco: `TRENDI_SEM_BANCO=1 streamlit run app.py`.")
        st.stop()

    if locais.empty or segmentos.empty:
        st.warning("Banco vazio. Rode `python -m scripts.init_db`.")
        st.stop()

    # Perfil escolhido na página Perfil: aplicado antes de criar os widgets,
    # pois o Streamlit não deixa alterar a chave de um widget já desenhado.
    if pendente := st.session_state.pop("perfil_pendente", None):
        st.session_state["id_local"], st.session_state["id_segmento"] = pendente

    st.session_state.setdefault("id_local", int(locais.iloc[0]["id"]))
    st.session_state.setdefault("id_segmento", int(segmentos.iloc[0]["id"]))

    with st.sidebar:
        if cache.SEM_BANCO:
            st.caption("Modo sem banco: dados simulados em memória.")
        st.markdown("### Contexto da análise")
        if nome := st.session_state.get("usuario_nome"):
            st.caption(f"Gestor: **{nome}**")
        st.selectbox("Local", locais["id"].tolist(), key="id_local",
                     format_func=dict(zip(locais["id"], locais["nome"])).get)
        st.selectbox("Segmento", segmentos["id"].tolist(), key="id_segmento",
                     format_func=dict(zip(segmentos["id"], segmentos["nome"])).get)

    st.session_state["nome_local"] = locais.set_index("id").loc[st.session_state["id_local"], "nome"]
    st.session_state["nome_segmento"] = segmentos.set_index("id").loc[st.session_state["id_segmento"], "nome"]


def contexto() -> tuple[int, int]:
    return st.session_state["id_local"], st.session_state["id_segmento"]


def subtitulo() -> None:
    st.caption(f"{st.session_state['nome_segmento']} · {st.session_state['nome_local']}")


def ranking_atual(id_local: int, id_segmento: int) -> pd.DataFrame:
    """Ranking de Onde investir com os pesos escolhidos lá (ou os padrão)."""
    pesos = st.session_state.get("pesos", relevancia.PESOS_PADRAO)
    if sum(pesos.values()) == 0:
        pesos = relevancia.PESOS_PADRAO
    hist = relevancia.calcular(cache.criterios(id_local, id_segmento), pesos)
    return relevancia.ranking(hist)


def ordem_plataformas(id_local: int, id_segmento: int) -> list[str]:
    """Plataformas na ordem do ranking de Onde investir."""
    ranking = ranking_atual(id_local, id_segmento)
    return ranking["plataforma"].tolist() if not ranking.empty else []


def aviso_confianca(ranking: pd.DataFrame) -> None:
    """Mostra a força da recomendação (forte, moderada ou empate técnico)."""
    nivel, texto = plano.confianca(ranking)
    if nivel == "forte":
        st.info(f"**Recomendação forte.** {texto}", icon=":material/verified:")
    elif nivel == "moderada":
        st.info(f"**Recomendação moderada.** {texto}", icon=":material/info:")
    else:
        st.warning(f"**Recomendação fraca.** {texto}", icon=":material/balance:")


def rotulo_premio(nome: str, ordem: list[str]) -> str:
    """Nome da plataforma com 🏆/🥈/🥉 conforme a posição no ranking."""
    pos = ordem.index(nome) if nome in ordem else len(PREMIOS)
    return f"{nome} {PREMIOS[pos]}" if pos < len(PREMIOS) else nome


def radio_plataformas(disponiveis, id_local: int, id_segmento: int) -> str:
    """Seletor de plataforma na ordem do ranking de Onde investir, com 🏆/🥈/🥉; as sem nota vão para o fim."""
    ordem = ordem_plataformas(id_local, id_segmento)
    opcoes = [p for p in ordem if p in set(disponiveis)] + sorted(set(disponiveis) - set(ordem))
    return st.radio("Plataforma (ordem do ranking de Onde investir)", opcoes, horizontal=True,
                    format_func=lambda p: rotulo_premio(p, ordem))
