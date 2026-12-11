"""Ponto de entrada do Trendi.  Rode com:  streamlit run app.py

Arquitetura clássica de SAD (três subsistemas + pipeline de ingestão):
    dados/       subsistema de dados: PostgreSQL, esquema e consultas SQL (psycopg2)
    modelos/     base de modelos: regras de decisão em pandas puro (sem banco, sem tela)
    interface/   subsistema de diálogo: páginas Streamlit
    etl/         ingestão: extrai das APIs (ou simula), trata com pandas e carrega no banco
"""
import streamlit as st

from interface import comum

st.set_page_config(page_title="Trendi · SAD para redes sociais", page_icon=comum.ICONE, layout="wide")
st.logo(comum.LOGO, icon_image=comum.ICONE, size="large")

paginas = st.navigation([
    st.Page("interface/paginas/perfil.py", title="Perfil", icon=":material/person:", default=True),
    st.Page("interface/paginas/painel.py", title="Onde investir", icon=":material/target:"),
    st.Page("interface/paginas/tendencias.py", title="Tendências", icon=":material/trending_up:"),
    st.Page("interface/paginas/horarios.py", title="Quando postar", icon=":material/schedule:"),
    st.Page("interface/paginas/plano.py", title="Plano da semana", icon=":material/event_note:"),
    st.Page("interface/paginas/fontes.py", title="Dados e ETL", icon=":material/database:"),
])

comum.barra_lateral()
paginas.run()
