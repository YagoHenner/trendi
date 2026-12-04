# Trendi

Sistema de apoio à decisão (SAD) para administradores de páginas em redes sociais.
O sistema ajuda a decidir **em qual plataforma investir**, **sobre quais assuntos falar** e **quando postar**.
Ele cruza dados do YouTube Data API v3 e do Google Trends.

Pipeline: **APIs → ETL (Python + pandas, via cron) → PostgreSQL → Streamlit (Plotly)**.

## Como rodar

### Rápido, sem banco (dados simulados em memória)

```bash
python -m venv .venv
source .venv/bin/activate          # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
TRENDI_SEM_BANCO=1 streamlit run app.py      # fish: env TRENDI_SEM_BANCO=1 streamlit run app.py
```

### Completo, com PostgreSQL

```bash
# 1. Ambiente Python
python -m venv .venv
source .venv/bin/activate          # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
cp .env.example .env               # ajuste DATABASE_URL e, se tiver, YOUTUBE_API_KEY

# 2. Banco (Docker) — ou use um PostgreSQL instalado e ajuste o .env
docker compose up -d

# 3. Cria o esquema e carrega o modo demo (perfis fictícios + dados simulados)
python -m scripts.init_db   # ATENÇÃO: apaga e recria as tabelas

# 4. Interface
streamlit run app.py
```

O sistema prioriza o **modo demo**: os perfis de gestores são fictícios e pré-carregados (não há cadastro),
e os dados são simulados com padrões plausíveis (origem "Simulado").

### Coleta real (opcional)

```bash
python -m etl.run_etl                        # padrão: regenera os dados simulados
python -m etl.run_etl --real                 # Google Trends + YouTube (precisa de YOUTUBE_API_KEY)
python -m etl.run_etl --real --sem-trends    # só YouTube
```

Agendamento semanal com cron (`crontab -e`):

```
0 3 * * 1 cd /caminho/trendi && .venv/bin/python -m etl.run_etl --real >> logs/etl.log 2>&1
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest -q
```

Os testes cobrem os modelos de decisão, a transformação do ETL e a abertura de todas as páginas.
Eles não precisam de banco.

## Arquitetura

MVP organizado segundo a arquitetura clássica de um SAD:

```
           ┌────────────────────── interface/ (diálogo) ──────────────────────┐
           │ páginas Streamlit + Plotly: perfil, onde investir, tendências,   │
           │ quando postar, fontes de dados                                   │
           └───────────────┬───────────────────────────────┬──────────────────┘
                           │ lê (com cache)                │ chama
                 ┌─────────▼─────────┐          ┌──────────▼──────────┐
                 │ dados/ (SGBD)     │          │ modelos/ (base de   │
                 │ PostgreSQL + SQL  │          │ modelos): pandas    │
                 │ via psycopg2      │          │ puro, sem banco     │
                 └─────────▲─────────┘          └─────────────────────┘
                           │ carrega
                 ┌─────────┴──────────────────────────────┐
                 │ etl/ — simulado (padrão) ou APIs reais │
                 │ YouTube Data API v3 + Google Trends    │
                 └────────────────────────────────────────┘
```

```
app.py              entrada do Streamlit (navegação)
dados/              conexao.py, dimensoes.py, fatos.py, schema.sql, memoria.py (modo sem banco)
modelos/            relevancia.py, tendencias.py, horarios.py
interface/          cache.py, comum.py, paginas/
etl/                catalogo.py, extract.py, transform.py, load.py, demo.py, run_etl.py
data/adesao.csv     adesão por plataforma/local (substituir por dados de relatórios reais)
docs/               análise do planejamento e DER revisado
tests/              testes automatizados (pytest)
```

## Documentação

- [Análise e correções do planejamento](docs/analise-planejamento.md)
- [DER revisado](docs/der.md)
