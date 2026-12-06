"""View: quando postar. Engajamento dos conteúdos do segmento por dia e horário de publicação."""
import plotly.express as px
import streamlit as st

from interface import cache, comum
from modelos import horarios

st.title("Quando postar")
comum.subtitulo()
id_local, id_segmento = comum.contexto()

conteudos = horarios.preparar(cache.conteudos(id_segmento))
if conteudos.empty:
    st.info("Sem conteúdos coletados para este segmento.")
    st.stop()

plataforma = comum.radio_plataformas(conteudos["plataforma"].unique(), id_local, id_segmento)
df = conteudos[conteudos["plataforma"] == plataforma]

mapa = horarios.mapa(df)
if janela := horarios.melhor_janela(mapa):
    dia, faixa, engajamento = janela
    st.success(f"Melhor janela observada: **{dia}, {faixa}** (engajamento mediano de {engajamento:.1f}%).")

st.subheader("Engajamento mediano (%) por dia e horário de publicação")
fig = px.imshow(mapa, text_auto=".1f", aspect="auto", color_continuous_scale=comum.ESCALA_CALOR,
                labels={"x": "Horário (Brasília)", "y": "", "color": "Engaj. %"})
st.plotly_chart(fig, width="stretch")
st.caption(f"{len(df)} conteúdos analisados · engajamento = (curtidas + comentários) / visualizações.")

st.subheader("Conteúdos com maior engajamento")
top = df.sort_values("engajamento_%", ascending=False).head(10)
st.dataframe(
    top[["titulo", "canal", "tendencia", "publicado_em", "visualizacoes", "engajamento_%"]],
    width="stretch", hide_index=True,
    column_config={
        "titulo": "Título", "canal": "Canal", "tendencia": "Assunto",
        "publicado_em": st.column_config.DatetimeColumn("Publicado em", format="DD/MM/YYYY HH:mm"),
        "visualizacoes": st.column_config.NumberColumn("Visualizações", format="localized"),
        "engajamento_%": st.column_config.NumberColumn("Engajamento", format="%.2f%%"),
    },
)
