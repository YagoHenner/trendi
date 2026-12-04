"""Model das tabelas de dimensão: local, segmento, plataforma, origem, tendência e usuário."""
import pandas as pd

from dados.conexao import consultar, executar


def listar_locais() -> pd.DataFrame:
    return consultar("SELECT id, nome, codigo_geo FROM local ORDER BY (estado IS NOT NULL), nome")


def listar_segmentos() -> pd.DataFrame:
    return consultar("SELECT id, nome, descricao FROM segmento ORDER BY nome")


def listar_plataformas() -> pd.DataFrame:
    return consultar("SELECT id, nome FROM plataforma ORDER BY nome")


def listar_tendencias(id_segmento: int | None = None) -> pd.DataFrame:
    sql = "SELECT id, nome, id_segmento FROM tendencia"
    if id_segmento is None:
        return consultar(sql + " ORDER BY nome")
    return consultar(sql + " WHERE id_segmento = %s ORDER BY nome", (id_segmento,))


def listar_usuarios() -> pd.DataFrame:
    return consultar(
        """
        SELECT u.id, u.nome, u.email, u.pagina, u.id_local, u.id_segmento,
               l.nome AS local, s.nome AS segmento
        FROM usuario u
        JOIN local l ON l.id = u.id_local
        JOIN segmento s ON s.id = u.id_segmento
        ORDER BY u.nome
        """
    )


# --- Auxiliares usados pelo ETL ---------------------------------------------

def obter_ou_criar(tabela: str, chave: dict, extras: dict | None = None) -> int:
    """Devolve o id da linha identificada por `chave`; se não existir, cria com `chave` + `extras`.

    `tabela` e os nomes de coluna vêm sempre do código (nunca do usuário), por isso podem ir no SQL.
    """
    filtro = " AND ".join(f"{c} IS NOT DISTINCT FROM %s" for c in chave)
    achado = consultar(f"SELECT id FROM {tabela} WHERE {filtro}", tuple(chave.values()))
    if not achado.empty:
        return int(achado.iloc[0]["id"])
    campos = {**chave, **(extras or {})}
    colunas = ", ".join(campos)
    marcadores = ", ".join(["%s"] * len(campos))
    return executar(
        f"INSERT INTO {tabela} ({colunas}) VALUES ({marcadores}) RETURNING id",
        tuple(campos.values()),
    )[0]
