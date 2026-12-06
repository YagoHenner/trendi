"""View: sobre o que falar. Mostra primeiro os assuntos do segmento em alta e,
abaixo, a evolução da popularidade que sustenta essa conclusão."""
from pathlib import Path

import matplotlib
import pandas as pd
import plotly.express as px
import streamlit as st
from wordcloud import WordCloud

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

# Frase que explica a comparação; o N dela é ajustado no slider ao lado.
frase, ajuste = st.columns([3, 1], vertical_alignment="center")
meses = ajuste.slider("Meses comparados", 1, 6, 3)
plural = "mês" if meses == 1 else "meses"
frase.markdown(
    f"Assuntos que mais cresceram no **{plataforma}**: a popularidade média dos "
    f"**últimos {meses} {plural}** comparada à dos **{meses} {plural} anteriores**."
)

alta = tendencias.em_alta(series, plataforma, meses)

FONTE_NUVEM = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf")


@st.cache_data
def nuvem(popularidade: tuple, variacao: tuple):
    """Nuvem de palavras (pacote wordcloud) com fundo transparente.

    Tamanho = popularidade atual; cor = verde em alta, laranja em queda, cinza estável.
    """
    cores = {nome: comum.COR_TEAL if v > 2 else comum.COR_LARANJA if v < -2 else "#8A9BB5"
             for nome, v in variacao}
    wc = WordCloud(width=1200, height=380, mode="RGBA", background_color=None, font_path=FONTE_NUVEM,
                   prefer_horizontal=0.85, relative_scaling=0.9, min_font_size=12, margin=8,
                   random_state=7, color_func=lambda word, **_: cores[word])
    # Eleva ao quadrado para acentuar a diferença de tamanho entre os assuntos.
    return wc.generate_from_frequencies({nome: p ** 2 for nome, p in popularidade}).to_image()


st.subheader("Assuntos do momento")
if alta.empty:
    st.info("Período curto demais para comparar. Diminua o número de meses.")
else:
    st.image(nuvem(tuple(zip(alta["tendencia"], alta["atual"])),
                   tuple(zip(alta["tendencia"], alta["crescimento_%"]))), width="stretch")
    st.caption("Tamanho: popularidade atual (0–100). Cor: verde em alta, laranja em queda, cinza estável. "
               "Os números de cada assunto estão no gráfico Em alta x em queda.")

df = series[series["plataforma"] == plataforma].assign(periodo_ref=lambda d: pd.to_datetime(d["periodo_ref"]))
periodos = sorted(df["periodo_ref"].unique())

esq, dir_ = st.columns([3, 2])
with esq:
    st.subheader("Popularidade ao longo do tempo")
    # Com muitos assuntos o gráfico fica poluído: por padrão, só os 5 que mais cresceram.
    destaque = alta["tendencia"].head(5).tolist() if not alta.empty else sorted(df["tendencia"].unique())[:5]
    escolhidos = st.multiselect("Assuntos no gráfico", sorted(df["tendencia"].unique()), default=destaque)
    df = df[df["tendencia"].isin(escolhidos)]
    fig = px.line(df, x="periodo_ref", y="popularidade", color="tendencia", markers=True,
                  labels={"periodo_ref": "Mês", "popularidade": "Popularidade (0–100)", "tendencia": "Assunto"})
    # Faixas com os dois períodos comparados.
    if len(periodos) >= 2 * meses:
        meio_mes = pd.Timedelta(days=15)
        faixas = [(periodos[-2 * meses], periodos[-meses - 1], "anteriores", "#E4E8EF", 0.05),
                  (periodos[-meses], periodos[-1], "últimos", comum.COR_TEAL, 0.12)]
        for inicio, fim, texto, cor, opacidade in faixas:
            fig.add_vrect(x0=inicio - meio_mes, x1=fim + meio_mes, fillcolor=cor, opacity=opacidade,
                          line_width=0, annotation_text=texto, annotation_position="top left")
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
