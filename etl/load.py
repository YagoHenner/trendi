"""Carga no PostgreSQL e recálculo da relevância."""
import pandas as pd

from etl import catalogo
from dados import dimensoes, fatos
from modelos import relevancia
from dados.conexao import consultar, inserir_lote


def carregar_catalogo() -> None:
    """Garante as dimensões fixas (idempotente)."""
    for nome, pais, estado, geo in catalogo.LOCAIS:
        dimensoes.obter_ou_criar("local", {"codigo_geo": geo}, {"nome": nome, "pais": pais, "estado": estado})
    for nome in catalogo.PLATAFORMAS:
        dimensoes.obter_ou_criar("plataforma", {"nome": nome})
    for nome, descricao, simulado in catalogo.ORIGENS:
        dimensoes.obter_ou_criar("origem", {"nome": nome}, {"descricao": descricao, "simulado": simulado})
    for segmento, (descricao, termos) in catalogo.SEGMENTOS.items():
        id_seg = dimensoes.obter_ou_criar("segmento", {"nome": segmento}, {"descricao": descricao})
        for termo in termos:
            dimensoes.obter_ou_criar("tendencia", {"nome": termo, "id_segmento": id_seg})
    segmentos, locais = ids("segmento"), ids("local", "codigo_geo")
    for nome, email, pagina, segmento, geo in catalogo.PERFIS:
        dimensoes.obter_ou_criar("usuario", {"email": email}, {
            "nome": nome, "pagina": pagina, "id_segmento": segmentos[segmento], "id_local": locais[geo]})


def ids(tabela: str, coluna: str = "nome") -> dict:
    """Mapa valor -> id de uma dimensão. `tabela`/`coluna` vêm sempre do código."""
    df = consultar(f"SELECT id, {coluna} FROM {tabela}")
    return dict(zip(df[coluna], df["id"].astype(int)))


def carregar_adesao(caminho_csv: str) -> int:
    """Lê data/adesao.csv (plataforma, codigo_geo, periodo_ref, porcentagem, origem)."""
    df = pd.read_csv(caminho_csv, parse_dates=["periodo_ref"])
    for nome in df["origem"].unique():
        dimensoes.obter_ou_criar("origem", {"nome": nome})
    plat, local, origem = ids("plataforma"), ids("local", "codigo_geo"), ids("origem")
    linhas = [
        (r.periodo_ref.date(), float(r.porcentagem), plat[r.plataforma], local[r.codigo_geo], origem[r.origem])
        for r in df.itertuples()
    ]
    inserir_lote(
        """
        INSERT INTO adesao (periodo_ref, porcentagem, id_plataforma, id_local, id_origem) VALUES %s
        ON CONFLICT (id_plataforma, id_local, periodo_ref)
        DO UPDATE SET porcentagem = EXCLUDED.porcentagem, id_origem = EXCLUDED.id_origem
        """,
        linhas,
    )
    return len(linhas)


def carregar_ocorrencias(df: pd.DataFrame) -> int:
    """df: id_tendencia, id_plataforma, id_local, id_origem, periodo_ref, popularidade."""
    linhas = [
        (r.periodo_ref, float(r.popularidade), int(r.id_tendencia), int(r.id_plataforma),
         int(r.id_local), int(r.id_origem))
        for r in df.itertuples()
    ]
    inserir_lote(
        """
        INSERT INTO ocorrencia (periodo_ref, popularidade, id_tendencia, id_plataforma, id_local, id_origem)
        VALUES %s
        ON CONFLICT (id_tendencia, id_plataforma, id_local, periodo_ref)
        DO UPDATE SET popularidade = EXCLUDED.popularidade, id_origem = EXCLUDED.id_origem,
                      coletado_em = now()
        """,
        linhas,
    )
    return len(linhas)


def carregar_conteudos(df: pd.DataFrame) -> int:
    """df: colunas de etl.transform.youtube_para_conteudos + id_plataforma, id_origem."""
    linhas = [
        (r.id_externo, r.titulo, r.canal, r.publicado_em.to_pydatetime(), int(r.visualizacoes),
         int(r.curtidas), int(r.comentarios), int(r.id_tendencia), int(r.id_plataforma), int(r.id_origem))
        for r in df.itertuples()
    ]
    inserir_lote(
        """
        INSERT INTO conteudo (id_externo, titulo, canal, publicado_em, visualizacoes, curtidas,
                              comentarios, id_tendencia, id_plataforma, id_origem)
        VALUES %s
        ON CONFLICT (id_plataforma, id_externo)
        DO UPDATE SET visualizacoes = EXCLUDED.visualizacoes, curtidas = EXCLUDED.curtidas,
                      comentarios = EXCLUDED.comentarios, coletado_em = now()
        """,
        linhas,
    )
    return len(linhas)


def recalcular_relevancia() -> int:
    """Recalcula a relevância de todos os locais/segmentos com os pesos padrão e grava."""
    ids_segmento = list(ids("segmento").values())
    criterios = relevancia.montar_criterios(
        fatos.adesao(), fatos.interesse_por_segmento(), fatos.engajamento_por_segmento(), ids_segmento
    )
    resultado = relevancia.calcular(criterios)
    resultado["periodo_ref"] = resultado["periodo_ref"].dt.date
    fatos.salvar_relevancia(resultado)
    return len(resultado)
