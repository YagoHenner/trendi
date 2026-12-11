"""View: transparência dos dados. Mostra de onde vem cada informação e quando foi coletada."""
import streamlit as st

from interface import cache

st.title("Dados e ETL")
st.markdown(
    "Por padrão o sistema roda em **modo demo**, com dados simulados. "
    "A coleta real (`python -m etl.run_etl --real`) é disparada pelo **cron**: extrai das APIs, "
    "trata com **pandas** e grava no **PostgreSQL**. Depois recalcula a tabela `relevancia`."
)

status = cache.resumo_origens()
if status.empty:
    st.info("Nenhum dado carregado.")
else:
    if status["simulado"].any():
        st.warning("Parte dos dados é **simulada** (origem 'Simulado'), usada para demonstração.")
    st.dataframe(status, width="stretch", hide_index=True)

st.code("# crontab -e  (toda segunda às 03:00)\n"
        "0 3 * * 1 cd /caminho/trendi && .venv/bin/python -m etl.run_etl --real >> logs/etl.log 2>&1",
        language="bash")

if st.button("Limpar cache do painel"):
    st.cache_data.clear()
    st.toast("Cache limpo.")
