"""View principal: em qual plataforma investir. O gestor ajusta os pesos dos
critérios (análise what-if) e o ranking é recalculado na hora."""
import pandas as pd
import plotly.express as px
import streamlit as st

from interface import cache, comum
from modelos import relevancia
from modelos.relevancia import PESOS_PADRAO

st.title("Onde investir")
comum.subtitulo()
id_local, id_segmento = comum.contexto()

with st.expander("Pesos dos critérios (simulação)", expanded=False):
    st.caption("Altere a importância de cada critério e veja como a recomendação muda. "
               "Os pesos são normalizados automaticamente.")
    c1, c2, c3 = st.columns(3)
    pesos = {
        "adesao": c1.slider("Adesão da plataforma no local", 0.0, 1.0, PESOS_PADRAO["adesao"], 0.05),
        "interesse": c2.slider("Interesse pelos assuntos do segmento", 0.0, 1.0, PESOS_PADRAO["interesse"], 0.05),
        "engajamento": c3.slider("Engajamento dos conteúdos", 0.0, 1.0, PESOS_PADRAO["engajamento"], 0.05),
    }

if sum(pesos.values()) == 0:
    st.warning("Defina ao menos um peso maior que zero.")
    st.stop()

hist = relevancia.calcular(cache.criterios(id_local, id_segmento), pesos).sort_values("periodo_ref")
ranking = relevancia.ranking(hist)
if ranking.empty:
    st.info("Ainda não há dados para este local/segmento.")
    st.stop()

st.success(relevancia.recomendar(ranking))

periodo = ranking["periodo_ref"].iloc[0]
cols = st.columns(min(len(ranking), 5))
for col, linha in zip(cols, ranking.itertuples()):
    delta = None if pd.isna(linha.variacao) else f"{linha.variacao:+.1f}"
    col.metric(linha.plataforma, f"{linha.pontuacao:.0f}", delta)
st.caption(f"Relevância 0–100 · referência: {periodo:%m/%Y} · variação em relação ao mês anterior")

with st.expander("Como a nota é calculada"):
    st.markdown(
        f"""
**Relevância** = (w₁·Adesão + w₂·Interesse + w₃·Engajamento) / (w₁ + w₂ + w₃), tudo na escala 0–100.

- **Adesão**: % da população do local que usa a plataforma.
- **Interesse**: popularidade média dos assuntos do segmento na plataforma, no mês.
- **Engajamento**: (curtidas + comentários) / visualizações; {relevancia.ENGAJAMENTO_REF:.0f}% ou mais vale 100.

Se um critério não tem dado para a plataforma, ele é ignorado e o peso dele é redistribuído entre os demais.
"""
    )

esq, dir_ = st.columns([3, 2])

with esq:
    st.subheader("Ranking de plataformas")
    cores = [comum.COR_DESTAQUE if i == 0 else comum.COR_BASE for i in range(len(ranking))]
    fig = px.bar(ranking, x="plataforma", y="pontuacao", text="pontuacao",
                 labels={"plataforma": "", "pontuacao": "Relevância"})
    fig.update_traces(marker_color=cores, texttemplate="%{text:.0f}", textposition="outside")
    fig.update_yaxes(range=[0, 105])
    st.plotly_chart(fig, width="stretch")

with dir_:
    st.subheader("Composição da nota")
    detalhe = ranking.set_index("plataforma")[["nota_adesao", "nota_interesse", "nota_engajamento", "pontuacao"]]
    detalhe.columns = ["Adesão", "Interesse", "Engajamento", "Relevância"]
    detalhe.index.name = "Plataforma"
    st.dataframe(detalhe.map(lambda v: "—" if pd.isna(v) else f"{v:.1f}"), width="stretch")
    st.caption("— = critério sem dado; o peso dele é redistribuído.")
    st.download_button(
        "Baixar ranking (CSV)", detalhe.round(1).to_csv().encode("utf-8"),
        file_name=f"ranking_{periodo:%Y-%m}.csv", mime="text/csv",
    )

st.subheader("Evolução da relevância")
fig = px.line(hist, x="periodo_ref", y="pontuacao", color="plataforma", markers=True,
              color_discrete_map=comum.CORES_PLATAFORMA,
              labels={"periodo_ref": "Mês", "pontuacao": "Relevância", "plataforma": "Plataforma"})
st.plotly_chart(fig, width="stretch")
