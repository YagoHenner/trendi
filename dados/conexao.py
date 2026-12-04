"""Acesso ao PostgreSQL com psycopg2 (SQL escrito direto, sem ORM)."""
from contextlib import contextmanager

import pandas as pd
import psycopg2
import psycopg2.extras

from config import DATABASE_URL


@contextmanager
def conexao():
    """Abre uma conexão, faz commit no fim ou rollback em caso de erro."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def consultar(sql: str, params=None) -> pd.DataFrame:
    """Executa um SELECT e devolve o resultado como DataFrame."""
    with conexao() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        colunas = [c.name for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=colunas)


def executar(sql: str, params=None):
    """Executa um comando (INSERT/UPDATE/DDL). Devolve a 1ª linha se houver RETURNING."""
    with conexao() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone() if cur.description else None


def inserir_lote(sql: str, linhas: list[tuple]) -> None:
    """INSERT em lote. O SQL deve ter 'VALUES %s' (psycopg2.extras.execute_values)."""
    if not linhas:
        return
    with conexao() as conn, conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, linhas, page_size=1000)


def executar_script(caminho: str) -> None:
    """Executa um arquivo .sql inteiro (usado para criar o esquema)."""
    with open(caminho, encoding="utf-8") as f, conexao() as conn, conn.cursor() as cur:
        cur.execute(f.read())
