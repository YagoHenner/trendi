"""Elementos compartilhados entre as páginas: contexto do gestor na barra lateral."""
import base64
from pathlib import Path

import streamlit as st

from interface import cache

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
