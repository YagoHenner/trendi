"""View: plano da semana. Junta as três análises (onde investir, sobre o que falar e
quando postar) numa agenda pronta de posts, que o gestor pode baixar."""
import plotly.express as px
import streamlit as st

from interface import cache, comum
from modelos import horarios, plano, tendencias

MESES_TENDENCIA = 3  # mesma janela padrão da página Tendências

st.title("Plano da semana")
comum.subtitulo()
id_local, id_segmento = comum.contexto()

ranking = comum.ranking_atual(id_local, id_segmento)
if ranking.empty:
    st.info("Ainda não há dados para este local/segmento.")
    st.stop()

total = st.slider("Quantos posts você consegue publicar por semana?", 1, 21, 7)

series = cache.ocorrencias(id_local, id_segmento)
conteudos = horarios.preparar(cache.conteudos(id_segmento))
distribuicao = plano.distribuir_posts(ranking, total)
alta = {p: tendencias.em_alta(series, p, MESES_TENDENCIA) for p in distribuicao["plataforma"]}
mapas = {p: horarios.mapa(conteudos[conteudos["plataforma"] == p]) for p in distribuicao["plataforma"]}
agenda = plano.montar(distribuicao, alta, mapas)

lider = distribuicao.iloc[0]
st.success(f"Concentre **{lider['posts']} de {total} posts** em **{lider['plataforma']}**. "
           f"Os demais seguem a ordem do ranking de Onde investir.")
comum.aviso_confianca(ranking)

esq, dir_ = st.columns([3, 2])
with esq:
    st.subheader("Agenda de posts")
    st.dataframe(
        agenda.assign(icone=agenda["plataforma"].map(comum.ICONES_PLATAFORMA))
              [["dia", "faixa", "icone", "plataforma", "assunto", "crescimento_%", "engajamento_%"]],
        width="stretch", hide_index=True,
        column_config={
            "dia": "Dia", "faixa": "Horário", "icone": st.column_config.ImageColumn("", width=40),
            "plataforma": "Plataforma", "assunto": "Assunto",
            "crescimento_%": st.column_config.NumberColumn(
                "Popularidade", format="%+.0f%%", help=f"Variação dos últimos {MESES_TENDENCIA} meses "
                                                       f"contra os {MESES_TENDENCIA} anteriores"),
            "engajamento_%": st.column_config.NumberColumn(
                "Engaj. esperado", format="%.1f%%", help="Engajamento mediano observado nessa janela"),
        },
    )
    b1, b2 = st.columns(2)
    b1.download_button("Baixar plano (TXT)", plano.em_texto(agenda).encode("utf-8"),
                       file_name="plano_da_semana.txt", mime="text/plain", width="stretch")
    b2.download_button("Baixar plano (CSV)", agenda.to_csv(index=False).encode("utf-8"),
                       file_name="plano_da_semana.csv", mime="text/csv", width="stretch")

with dir_:
    st.subheader("Posts por plataforma")
    fig = px.pie(distribuicao, names="plataforma", values="posts", hole=0.55,
                 color="plataforma", color_discrete_map=comum.CORES_PLATAFORMA)
    fig.update_traces(textinfo="value+label", hovertemplate="%{label}: %{value} posts<extra></extra>")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

with st.expander("Como o plano é montado"):
    st.markdown(
        f"""
1. **Onde investir**: plataformas com relevância abaixo de **{plano.CORTE:.0%}** da nota da líder ficam de fora.
   As demais dividem os posts conforme a vantagem sobre esse corte: um líder destacado concentra os posts,
   e um empate os divide. Os pesos são os escolhidos em Onde investir.
2. **Sobre o que falar**: cada post recebe um assunto em alta na plataforma
   (últimos {MESES_TENDENCIA} meses contra os {MESES_TENDENCIA} anteriores), do que mais cresceu para o que menos cresceu.
3. **Quando postar**: cada post vai para uma das janelas de maior engajamento da plataforma,
   evitando repetir o mesmo dia.

Mude os pesos em Onde investir ou o número de posts acima, e o plano é refeito na hora.
"""
    )
