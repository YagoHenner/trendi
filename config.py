"""Configuração lida do arquivo .env (veja .env.example)."""
import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://trendi:trendi@localhost:5432/trendi")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
# 1 = roda a interface com dados simulados em memória, sem PostgreSQL.
SEM_BANCO = os.getenv("TRENDI_SEM_BANCO", "0") == "1"
