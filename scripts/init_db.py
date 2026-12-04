"""Cria (ou RECRIA, apagando tudo) o esquema do banco e carrega o modo demo:
catálogo, perfis fictícios, adesão e dados simulados.

    python -m scripts.init_db
"""
from pathlib import Path

from etl import run_etl
from dados.conexao import executar_script

SCHEMA = Path(__file__).resolve().parent.parent / "dados" / "schema.sql"

if __name__ == "__main__":
    executar_script(str(SCHEMA))
    print(f"Esquema criado a partir de {SCHEMA.name}.")
    run_etl.main([])
