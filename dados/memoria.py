"""Fonte de dados em memória: mesma interface de `dimensoes` e `fatos`, sem PostgreSQL.

Ativada com TRENDI_SEM_BANCO=1. Gera os mesmos dados simulados do modo demo
(etl/demo.py + data/adesao.csv) para apresentar ou testar sem subir o banco.
"""
from functools import lru_cache
from pathlib import Path

import pandas as pd

from etl import catalogo, demo

ADESAO_CSV = Path(__file__).resolve().parent.parent / "data" / "adesao.csv"


@lru_cache(maxsize=1)
def _base() -> dict[str, pd.DataFrame]:
    locais = pd.DataFrame(
        [(i + 1, nome, estado, geo) for i, (nome, _, estado, geo) in enumerate(catalogo.LOCAIS)],
        columns=["id", "nome", "estado", "codigo_geo"],
    )
    segmentos = pd.DataFrame(
        [(i + 1, nome, desc) for i, (nome, (desc, _)) in enumerate(catalogo.SEGMENTOS.items())],
        columns=["id", "nome", "descricao"],
    )
    plataformas = pd.DataFrame(list(enumerate(catalogo.PLATAFORMAS, 1)), columns=["id", "nome"])
    tendencias = pd.DataFrame(
        [(nome, id_seg, seg) for id_seg, (seg, (_, termos)) in enumerate(catalogo.SEGMENTOS.items(), 1)
         for nome in termos],
        columns=["nome", "id_segmento", "segmento"],
    )
    tendencias.insert(0, "id", range(1, len(tendencias) + 1))

    ids_plat = dict(zip(plataformas["nome"], plataformas["id"]))
    ids_local = dict(zip(locais["codigo_geo"], locais["id"]))
    ocorrencias, conteudos = demo.gerar(tendencias, ids_plat, ids_local)

    adesao = pd.read_csv(ADESAO_CSV)
    adesao["id_plataforma"] = adesao["plataforma"].map(ids_plat)
    adesao["id_local"] = adesao["codigo_geo"].map(ids_local)
    adesao["periodo_ref"] = pd.to_datetime(adesao["periodo_ref"]).dt.date
    adesao = adesao.rename(columns={"porcentagem": "adesao"})

    ids_seg = dict(zip(segmentos["nome"], segmentos["id"]))
    usuarios = pd.DataFrame(
        [(i, nome, email, pagina, ids_local[geo], ids_seg[seg])
         for i, (nome, email, pagina, seg, geo) in enumerate(catalogo.PERFIS, 1)],
        columns=["id", "nome", "email", "pagina", "id_local", "id_segmento"],
    )
    usuarios["local"] = usuarios["id_local"].map(dict(zip(locais["id"], locais["nome"])))
    usuarios["segmento"] = usuarios["id_segmento"].map(dict(zip(segmentos["id"], segmentos["nome"])))

    nomes_tend = tendencias[["id", "nome", "id_segmento"]].rename(columns={"id": "id_tendencia", "nome": "tendencia"})
    nomes_plat = plataformas.rename(columns={"id": "id_plataforma", "nome": "plataforma"})
    return {
        "locais": locais, "segmentos": segmentos, "plataformas": plataformas,
        "usuarios": usuarios.sort_values("nome"), "adesao": adesao,
        "ocorrencias": ocorrencias.merge(nomes_tend, on="id_tendencia").merge(nomes_plat, on="id_plataforma"),
        "conteudos": conteudos.merge(nomes_tend, on="id_tendencia").merge(nomes_plat, on="id_plataforma"),
    }


# --- mesmas assinaturas de dados.dimensoes -----------------------------------

def listar_locais() -> pd.DataFrame:
    df = _base()["locais"]
    return df.sort_values(["estado", "nome"], na_position="first")[["id", "nome", "codigo_geo"]]


def listar_segmentos() -> pd.DataFrame:
    return _base()["segmentos"].sort_values("nome")


def listar_plataformas() -> pd.DataFrame:
    return _base()["plataformas"].sort_values("nome")


def listar_usuarios() -> pd.DataFrame:
    return _base()["usuarios"]


# --- mesmas assinaturas de dados.fatos ---------------------------------------

def adesao(id_local: int | None = None) -> pd.DataFrame:
    df = _base()["adesao"]
    if id_local is not None:
        df = df[df["id_local"] == id_local]
    return df[["id_local", "id_plataforma", "plataforma", "periodo_ref", "adesao"]]


def interesse_por_segmento(id_local: int | None = None) -> pd.DataFrame:
    df = _base()["ocorrencias"]
    if id_local is not None:
        df = df[df["id_local"] == id_local]
    return (df.groupby(["id_local", "id_plataforma", "id_segmento", "periodo_ref"], as_index=False)["popularidade"]
              .mean().rename(columns={"popularidade": "interesse"}))


def engajamento_por_segmento() -> pd.DataFrame:
    df = _base()["conteudos"].copy()
    df["periodo_ref"] = df["publicado_em"].dt.tz_convert(None).dt.to_period("M").dt.to_timestamp().dt.date
    g = (df.groupby(["id_plataforma", "id_segmento", "periodo_ref"], as_index=False)
           [["curtidas", "comentarios", "visualizacoes"]].sum())
    g["engajamento_taxa"] = (g["curtidas"] + g["comentarios"]) / g["visualizacoes"] * 100
    return g[["id_plataforma", "id_segmento", "periodo_ref", "engajamento_taxa"]]


def ocorrencias(id_local: int, id_segmento: int) -> pd.DataFrame:
    df = _base()["ocorrencias"]
    df = df[(df["id_local"] == id_local) & (df["id_segmento"] == id_segmento)].assign(origem="Simulado")
    return df[["tendencia", "plataforma", "periodo_ref", "popularidade", "origem"]].sort_values("periodo_ref")


def conteudos(id_segmento: int) -> pd.DataFrame:
    df = _base()["conteudos"]
    df = df[df["id_segmento"] == id_segmento].assign(origem="Simulado")
    return df[["titulo", "canal", "publicado_em", "visualizacoes", "curtidas", "comentarios",
               "tendencia", "plataforma", "origem"]]


def resumo_origens() -> pd.DataFrame:
    b = _base()
    return pd.DataFrame(
        [("Simulado", True, "adesao", len(b["adesao"]), None),
         ("Simulado", True, "conteudo", len(b["conteudos"]), None),
         ("Simulado", True, "ocorrencia", len(b["ocorrencias"]), None)],
        columns=["origem", "simulado", "tabela", "linhas", "ultima_coleta"],
    )
