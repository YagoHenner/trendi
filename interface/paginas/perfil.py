"""View: escolha entre perfis fictícios de gestores. O perfil define local e segmento da análise."""
import streamlit as st

from interface import cache, comum

st.image(comum.LOGO, width=280)
st.markdown(
    "Sistema de apoio à decisão para gestores de páginas em redes sociais: "
    "**em qual plataforma investir**, **sobre o que falar** e **quando postar**."
)
st.info("Modo demonstração: os perfis e os dados abaixo são fictícios.", icon=":material/info:")

perfis = cache.perfis()
if perfis.empty:
    st.warning("Nenhum perfil carregado. Rode `python -m scripts.init_db`.")
    st.stop()

st.subheader("Escolha um perfil")
ativo = st.session_state.get("usuario_id")
colunas = st.columns(3)
for i, p in enumerate(perfis.itertuples()):
    with colunas[i % 3].container(border=True):
        st.markdown(f"**{p.pagina}**")
        st.caption(f"{p.nome} · {p.segmento} · {p.local}")
        if p.id == ativo:
            st.button("Perfil ativo", key=f"perfil_{p.id}", disabled=True, width="stretch")
        elif st.button("Usar este perfil", key=f"perfil_{p.id}", type="primary", width="stretch"):
            st.session_state["usuario_id"] = int(p.id)
            st.session_state["usuario_nome"] = f"{p.nome} ({p.pagina})"
            st.session_state["perfil_pendente"] = (int(p.id_local), int(p.id_segmento))
            st.switch_page("interface/paginas/painel.py")
