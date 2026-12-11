"""Configuração dos testes: roda tudo sem PostgreSQL (dados simulados em memória)."""
import os
import sys
from pathlib import Path

os.environ["TRENDI_SEM_BANCO"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
