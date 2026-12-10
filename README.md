# Trendi

Sistema de apoio à decisão (SAD) para quem administra páginas em redes sociais.
A partir de dados de uso das plataformas, buscas no Google Trends e vídeos do YouTube, o Trendi responde três perguntas:

| Pergunta | Página | Como responde |
|---|---|---|
| Em qual plataforma investir? | Onde investir | Ranking por nota de relevância (0–100). Os pesos são ajustáveis na tela (análise *what-if*). |
| Sobre o que falar? | Tendências | Assuntos do segmento em alta: média dos últimos N meses contra a dos N anteriores (N ajustável, padrão 3). |
| Quando postar? | Quando postar | Mapa de calor do engajamento mediano por dia da semana e faixa de 3 horas. |
| O que fazer nesta semana? | Plano da semana | Junta as três respostas numa agenda de posts (plataforma, dia, horário e assunto), com download. |

Cada recomendação vem com um **grau de confiança** (forte, moderada ou empate técnico), calculado pela vantagem do líder sobre o 2º colocado e pelos critérios com dado.

A página **Perfil** escolhe um gestor fictício, que define o local e o segmento analisados.
A página **Dados e ETL** mostra a origem de cada dado e se ele é simulado.

## Como rodar

Requer **Python 3.10+** (testado no 3.14).
No macOS, o `python3` do sistema é o 3.9: instale um mais novo (`brew install python@3.14`) e crie o venv com `python3.14 -m venv .venv`.

### Sem banco (mais rápido)

Os dados simulados ficam em memória. Basta para ver todas as telas.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
TRENDI_SEM_BANCO=1 streamlit run app.py
```

### Com PostgreSQL

```bash
cp .env.example .env          # ajuste DATABASE_URL e, se for coletar dados reais, YOUTUBE_API_KEY
docker compose up -d          # ou use um PostgreSQL próprio
python -m scripts.init_db     # apaga e recria as tabelas, depois carrega os dados simulados
streamlit run app.py
```

### Dados simulados e coleta real

O padrão é o **modo demo**: perfis fictícios e dados simulados com padrões plausíveis, marcados como "Simulado".
Assim a apresentação não depende de internet nem de cota de API.

```bash
python -m etl.run_etl                       # regenera os dados simulados
python -m etl.run_etl --real                # Google Trends + YouTube (precisa de YOUTUBE_API_KEY)
python -m etl.run_etl --real --sem-trends   # só YouTube
```

Para coletar toda semana, agende no cron (`crontab -e`):

```
0 3 * * 1 cd /caminho/trendi && .venv/bin/python -m etl.run_etl --real >> logs/etl.log 2>&1
```

**Limites das fontes reais.** Só o YouTube tem API aberta; Instagram, TikTok, Facebook e LinkedIn continuam simulados.
A adesão por plataforma vem de `data/adesao.csv`, com valores ilustrativos a substituir por dados de relatório (ex.: DataReportal).
O local vai até estado (`BR-SE`), porque nenhuma das fontes entrega dados por cidade.

## Arquitetura

O código segue os três componentes do modelo de SAD de Sprague e Carlson: **dados**, **modelos** e **diálogo**.
A divisão deixa explícito o que é dado, o que é regra de decisão e o que é tela. Na prática, isso permite:

- testar as regras de decisão sem banco e sem Streamlit;
- trocar a fonte de dados (PostgreSQL ou memória) sem tocar em modelos nem telas.

```mermaid
flowchart LR
    APIs["YouTube Data API v3<br>Google Trends"] --> ETL["etl/<br>extração e carga"]
    SIM["dados simulados"] --> ETL
    ETL --> DADOS["dados/<br>PostgreSQL via SQL"]
    DADOS --> UI["interface/<br>Streamlit + Plotly"]
    MODELOS["modelos/<br>regras de decisão"] --> UI
```

| Pasta | Papel | Depende de |
|---|---|---|
| `dados/` | **Dados.** Esquema e consultas SQL com psycopg2, sem ORM. `memoria.py` tem a mesma interface com dados em memória (`TRENDI_SEM_BANCO=1`). | — |
| `modelos/` | **Modelos.** Funções pandas puras: relevância, tendências em alta e melhor horário. | nada do projeto |
| `interface/` | **Diálogo.** Páginas Streamlit, barra lateral e cache das consultas. | `dados`, `modelos` |
| `etl/` | **Ingestão.** Coleta (ou simula), transforma e grava no banco. Ao fim, grava a relevância com os pesos padrão. | `dados`, `modelos` |

### Nota de relevância

Regra central, em `modelos/relevancia.py`:

```
relevância = (w₁·adesão + w₂·interesse + w₃·engajamento) / (w₁ + w₂ + w₃)
```

- **adesão**: % da população do local que usa a plataforma;
- **interesse**: popularidade média dos assuntos do segmento na plataforma;
- **engajamento**: (curtidas + comentários) / visualizações; 10% ou mais vale 100.

Pesos padrão: 0,4 / 0,4 / 0,2. Se um critério não tem dado, ele sai da conta e os pesos dos outros são redistribuídos.
Assim, uma plataforma sem coleta de vídeos não fica com nota zero.

## Estrutura

```
app.py              entrada do Streamlit (registra as páginas)
config.py           variáveis de ambiente
dados/              conexao.py, dimensoes.py, fatos.py, memoria.py, schema.sql
modelos/            relevancia.py, tendencias.py, horarios.py, plano.py
interface/          cache.py, comum.py, paginas/
etl/                catalogo.py, extract.py, transform.py, load.py, demo.py, run_etl.py
scripts/init_db.py  recria o esquema e carrega o modo demo
data/adesao.csv     adesão por plataforma e local
tests/              pytest
docs/               análise do planejamento e DER
```

## Testes

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
```

Cobrem os modelos, a transformação do ETL e a abertura de todas as páginas. Não precisam de banco.

## Documentação

- [Análise e correções do planejamento](docs/analise-planejamento.md): o que mudou em relação aos slides e ao esboço do banco, e por quê.
- [Diagrama entidade-relacionamento](docs/der.md)
