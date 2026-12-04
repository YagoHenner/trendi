"""Leituras do subsistema de dados com cache do Streamlit (evita consultar o banco a cada clique)."""
import pandas as pd
import streamlit as st

from config import SEM_BANCO
from modelos import relevancia

if SEM_BANCO:  # mesma interface, dados simulados em memória
    from dados import memoria as dimensoes
    from dados import memoria as fatos
else:
    from dados import dimensoes, fatos

TTL = 600


@st.cache_data(ttl=TTL)
def locais_e_segmentos():
    return dimensoes.listar_locais(), dimensoes.listar_segmentos()


@st.cache_data(ttl=TTL)
def perfis() -> pd.DataFrame:
    return dimensoes.listar_usuarios()


@st.cache_data(ttl=TTL)
def criterios(id_local: int, id_segmento: int) -> pd.DataFrame:
    """Tabela de critérios (adesão, interesse, engajamento) por plataforma e mês."""
    crit = relevancia.montar_criterios(
        fatos.adesao(id_local), fatos.interesse_por_segmento(id_local),
        fatos.engajamento_por_segmento(), [id_segmento],
    )
    plataformas = dimensoes.listar_plataformas().rename(columns={"id": "id_plataforma", "nome": "plataforma"})
    return crit.merge(plataformas, on="id_plataforma")


@st.cache_data(ttl=TTL)
def ocorrencias(id_local: int, id_segmento: int) -> pd.DataFrame:
    df = fatos.ocorrencias(id_local, id_segmento)
    df["periodo_ref"] = pd.to_datetime(df["periodo_ref"])
    return df


@st.cache_data(ttl=TTL)
def conteudos(id_segmento: int) -> pd.DataFrame:
    return fatos.conteudos(id_segmento)


def resumo_origens() -> pd.DataFrame:
    return fatos.resumo_origens()
