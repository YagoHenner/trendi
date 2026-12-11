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
    # O Streamlit apaga o estado dos widgets ao trocar de página. Os pesos ficam guardados em
    # session_state["pesos"] para valerem também em Tendências e voltarem iguais a esta página.
    salvos = st.session_state.get("pesos", PESOS_PADRAO)
    for criterio in PESOS_PADRAO:
        st.session_state.setdefault(f"peso_{criterio}", salvos[criterio])
    c1, c2, c3 = st.columns(3)
    c1.slider("Adesão da plataforma no local", 0.0, 1.0, step=0.05, key="peso_adesao")
    c2.slider("Interesse pelos assuntos do segmento", 0.0, 1.0, step=0.05, key="peso_interesse")
    c3.slider("Engajamento dos conteúdos", 0.0, 1.0, step=0.05, key="peso_engajamento")
    pesos = {criterio: st.session_state[f"peso_{criterio}"] for criterio in PESOS_PADRAO}
    st.session_state["pesos"] = pesos

if sum(pesos.values()) == 0:
    st.warning("Defina ao menos um peso maior que zero.")
    st.stop()

hist = relevancia.calcular(cache.criterios(id_local, id_segmento), pesos).sort_values("periodo_ref")
ranking = relevancia.ranking(hist)
if ranking.empty:
    st.info("Ainda não há dados para este local/segmento.")
    st.stop()

st.success(relevancia.recomendar(ranking))
comum.aviso_confianca(ranking)

periodo = ranking["periodo_ref"].iloc[0]
PREMIOS = comum.PREMIOS
icones = comum.ICONES_PLATAFORMA

# Com ícone no rótulo, o Streamlit dimensiona a coluna do nome antes de a imagem
# carregar e corta o texto com reticências. Aqui o nome ocupa a largura do cartão.
st.html("""<style>
[data-testid="stMetricLabel"] { grid-template-columns: minmax(0, 1fr) auto !important; }
[data-testid="stMetricLabel"] [data-testid="stMarkdownContainer"] { width: 100% !important; }
</style>""")

cols = st.columns(min(len(ranking), 5))
for i, (col, linha) in enumerate(zip(cols, ranking.itertuples())):
    delta = None if pd.isna(linha.variacao) else f"{linha.variacao:+.1f}"
    rotulo = f"![]({icones[linha.plataforma]}) {linha.plataforma}" if linha.plataforma in icones else linha.plataforma
    valor = f"{linha.pontuacao:.0f}" + (f" {PREMIOS[i]}" if i < len(PREMIOS) else "")
    col.metric(rotulo, valor, delta)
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
    # Rótulos maiores com troféu e medalhas à direita; o líder ganha negrito e fonte um pouco maior.
    rotulos = [f"{p:.0f} {PREMIOS[i]}" if i < len(PREMIOS) else f"{p:.0f}"
               for i, p in enumerate(ranking["pontuacao"])]
    rotulos[0] = f"<b>{rotulos[0]}</b>"
    tamanhos = [20 if i == 0 else 16 for i in range(len(ranking))]
    fig.update_traces(marker_color=cores, text=rotulos, texttemplate="%{text}", textposition="outside",
                      textfont_size=tamanhos, cliponaxis=False)
    fig.update_yaxes(range=[0, 108])
    # Ícone da plataforma logo acima do nome, entre o eixo e o rótulo.
    for nome in ranking["plataforma"]:
        if nome in icones:
            fig.add_layout_image(source=icones[nome], xref="x", yref="paper", x=nome, y=-0.02,
                                 sizex=0.4, sizey=0.09, xanchor="center", yanchor="top")
    fig.update_xaxes(ticklabelstandoff=34)
    st.plotly_chart(fig, width="stretch")

with dir_:
    st.subheader("Composição da nota")
    detalhe = ranking.set_index("plataforma")[["nota_adesao", "nota_interesse", "nota_engajamento", "pontuacao"]]
    detalhe.columns = ["Adesão", "Interesse", "Engajamento", "Relevância"]
    detalhe.index.name = "Plataforma"
    tabela = detalhe.map(lambda v: "—" if pd.isna(v) else f"{v:.1f}").reset_index()
    tabela.insert(0, "Ícone", tabela["Plataforma"].map(icones))
    st.dataframe(tabela, width="stretch", hide_index=True,
                 column_config={"Ícone": st.column_config.ImageColumn("", width=40)})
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
