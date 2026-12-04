"""Elementos compartilhados entre as páginas: contexto do gestor na barra lateral."""
import streamlit as st

from interface import cache

COR_DESTAQUE = "#F0A35E"   # laranja dos slides: a opção recomendada
COR_BASE = "#2EC4B6"       # verde-água dos slides: demais opções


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
