"""View: sobre o que falar. Popularidade dos assuntos do segmento e os que estão em alta."""
import plotly.express as px
import streamlit as st

from interface import cache, comum
from modelos import tendencias

st.title("Tendências")
comum.subtitulo()
id_local, id_segmento = comum.contexto()

series = cache.ocorrencias(id_local, id_segmento)
if series.empty:
    st.info("Sem ocorrências coletadas para este local/segmento.")
    st.stop()

plataforma = st.radio("Plataforma", sorted(series["plataforma"].unique()), horizontal=True)
meses = st.slider("Comparar os últimos N meses com os N anteriores", 1, 6, 3)

alta = tendencias.em_alta(series, plataforma, meses)
if not alta.empty:
    top = alta.iloc[0]
    st.success(f"Assunto em maior alta: **{top['tendencia']}** "
               f"({top['crescimento_%']:+.0f}% em relação ao período anterior).")

esq, dir_ = st.columns([3, 2])
with esq:
    st.subheader("Popularidade ao longo do tempo")
    df = series[series["plataforma"] == plataforma]
    fig = px.line(df, x="periodo_ref", y="popularidade", color="tendencia", markers=True,
                  labels={"periodo_ref": "Mês", "popularidade": "Popularidade (0–100)", "tendencia": "Assunto"})
    st.plotly_chart(fig, width="stretch")
    st.caption("Origem: " + ", ".join(sorted(df["origem"].unique())))

with dir_:
    st.subheader("Em alta x em queda")
    if alta.empty:
        st.info("Período curto demais para comparar.")
    else:
        alta["situacao"] = alta["crescimento_%"].gt(0).map({True: "Em alta", False: "Em queda"})
        fig = px.bar(alta, x="crescimento_%", y="tendencia", orientation="h", color="situacao",
                     color_discrete_map={"Em alta": comum.COR_BASE, "Em queda": comum.COR_DESTAQUE},
                     labels={"crescimento_%": "Variação (%)", "tendencia": "", "situacao": ""})
        fig.update_traces(hovertemplate="%{y}: %{x:+.1f}%<extra></extra>")
        fig.update_layout(showlegend=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, width="stretch")
