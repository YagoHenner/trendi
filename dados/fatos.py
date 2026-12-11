"""Model das tabelas de fato: adesão, ocorrência, conteúdo e relevância."""
import pandas as pd

from dados.conexao import consultar, inserir_lote


def adesao(id_local: int | None = None) -> pd.DataFrame:
    sql = """
        SELECT a.id_local, a.id_plataforma, p.nome AS plataforma, a.periodo_ref,
               a.porcentagem::float AS adesao
        FROM adesao a JOIN plataforma p ON p.id = a.id_plataforma
    """
    if id_local is None:
        return consultar(sql)
    return consultar(sql + " WHERE a.id_local = %s", (id_local,))


def interesse_por_segmento(id_local: int | None = None) -> pd.DataFrame:
    """Média da popularidade das tendências de cada segmento, por plataforma/local/mês."""
    sql = """
        SELECT o.id_local, o.id_plataforma, t.id_segmento, o.periodo_ref,
               AVG(o.popularidade)::float AS interesse
        FROM ocorrencia o JOIN tendencia t ON t.id = o.id_tendencia
        {where}
        GROUP BY o.id_local, o.id_plataforma, t.id_segmento, o.periodo_ref
    """
    if id_local is None:
        return consultar(sql.format(where=""))
    return consultar(sql.format(where="WHERE o.id_local = %s"), (id_local,))


def engajamento_por_segmento() -> pd.DataFrame:
    """Taxa de engajamento (%) = (curtidas + comentários) / visualizações, por plataforma/segmento/mês."""
    return consultar(
        """
        SELECT c.id_plataforma, t.id_segmento,
               date_trunc('month', c.publicado_em)::date AS periodo_ref,
               (SUM(c.curtidas + c.comentarios)::float
                / NULLIF(SUM(c.visualizacoes), 0) * 100) AS engajamento_taxa
        FROM conteudo c JOIN tendencia t ON t.id = c.id_tendencia
        GROUP BY c.id_plataforma, t.id_segmento, date_trunc('month', c.publicado_em)
        """
    )


def ocorrencias(id_local: int, id_segmento: int) -> pd.DataFrame:
    return consultar(
        """
        SELECT t.nome AS tendencia, p.nome AS plataforma, o.periodo_ref,
               o.popularidade::float AS popularidade, og.nome AS origem
        FROM ocorrencia o
        JOIN tendencia t ON t.id = o.id_tendencia
        JOIN plataforma p ON p.id = o.id_plataforma
        JOIN origem og ON og.id = o.id_origem
        WHERE o.id_local = %s AND t.id_segmento = %s
        ORDER BY o.periodo_ref
        """,
        (id_local, id_segmento),
    )


def conteudos(id_segmento: int) -> pd.DataFrame:
    return consultar(
        """
        SELECT c.titulo, c.canal, c.publicado_em, c.visualizacoes, c.curtidas, c.comentarios,
               t.nome AS tendencia, p.nome AS plataforma, og.nome AS origem
        FROM conteudo c
        JOIN tendencia t ON t.id = c.id_tendencia
        JOIN plataforma p ON p.id = c.id_plataforma
        JOIN origem og ON og.id = c.id_origem
        WHERE t.id_segmento = %s
        """,
        (id_segmento,),
    )


def salvar_relevancia(df: pd.DataFrame) -> None:
    """Grava (ou atualiza) as pontuações calculadas. df: id_local, id_plataforma, id_segmento, periodo_ref, pontuacao."""
    linhas = [
        (r.periodo_ref, round(float(r.pontuacao), 2), int(r.id_local), int(r.id_plataforma), int(r.id_segmento))
        for r in df.itertuples()
    ]
    inserir_lote(
        """
        INSERT INTO relevancia (periodo_ref, pontuacao, id_local, id_plataforma, id_segmento)
        VALUES %s
        ON CONFLICT (id_local, id_plataforma, id_segmento, periodo_ref)
        DO UPDATE SET pontuacao = EXCLUDED.pontuacao, calculado_em = now()
        """,
        linhas,
    )


def resumo_origens() -> pd.DataFrame:
    """Quantas linhas cada origem alimentou e quando foi a última coleta."""
    return consultar(
        """
        SELECT og.nome AS origem, og.simulado, f.tabela, COUNT(*) AS linhas, MAX(f.coletado_em) AS ultima_coleta
        FROM (
            SELECT id_origem, 'ocorrencia' AS tabela, coletado_em FROM ocorrencia
            UNION ALL SELECT id_origem, 'conteudo', coletado_em FROM conteudo
            UNION ALL SELECT id_origem, 'adesao', NULL::timestamptz FROM adesao
        ) f
        JOIN origem og ON og.id = f.id_origem
        GROUP BY og.nome, og.simulado, f.tabela
        ORDER BY og.nome, f.tabela
        """
    )
