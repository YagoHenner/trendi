# CLAUDE.md — contexto do projeto Trendi

Este arquivo guarda o contexto para continuar o desenvolvimento com o Claude Code em qualquer máquina.
**Mantenha-o atualizado**: ao fim de cada sessão relevante, atualize "Estado atual" e "Próximos passos".

## Regras do repositório (obrigatórias)

- **Nunca** adicionar `Co-Authored-By: Claude ...` nem "Generated with Claude Code" em commits ou PRs.
  O autor do projeto pediu isso explicitamente. `.claude/settings.json` já desliga a atribuição; mesmo assim, não escreva essas linhas manualmente.
- Idioma: código, comentários, docs e UI em **português (pt-BR)**.
- Escopo **simples**: trabalho de faculdade (disciplina de Sistemas de Apoio à Decisão, UFS).
  O objetivo é mostrar o funcionamento de um SAD e do Streamlit. Evite overengineering.
- Commits: Conventional Commits, com `type` em inglês (feat, fix, docs, test, chore, refactor) e a descrição em português.
- Banco acessado com **psycopg2 e SQL direto, sem ORM**, como foi definido nos slides do projeto.
- **Modo demo é a prioridade**: dados simulados são o padrão (`run_etl` sem flag) e a coleta real é opcional (`--real`).
- **Sem cadastro de usuário**: os gestores são perfis fictícios pré-carregados de `etl/catalogo.py` (`PERFIS`), e a página Perfil só permite escolher um deles. Não reintroduza cadastro/login.

## O que é

SAD para administradores de páginas em redes sociais. Ele responde a três perguntas:
1. **Onde investir?** Ranking de plataformas por relevância, com pesos ajustáveis (what-if).
2. **Sobre o que falar?** Assuntos do segmento em alta.
3. **Quando postar?** Mapa de calor do engajamento por dia/horário.

A página **Plano da semana** junta as três respostas numa agenda de posts pronta. É o valor agregado do MVP: o sistema entrega a decisão, não só gráficos.

Pipeline: YouTube Data API v3 + Google Trends (pytrends) → ETL Python/pandas (cron) → PostgreSQL → Streamlit + Plotly.

## Arquitetura (clássica de SAD)

O projeto é um **MVP** (produto mínimo viável). O código segue os três componentes do SAD de Sprague e Carlson
(dados, modelos e diálogo), mais o pipeline de ingestão. O motivo: testar as regras sem banco nem tela e trocar a fonte de dados sem mexer no resto.
Não use MVC: a camada de controllers foi removida de propósito.
Fluxo de dependência: `interface → modelos` e `interface → dados`. O ETL usa `dados` e `modelos`.
`modelos` não importa nada do projeto.

- `dados/` — **subsistema de dados**.
  - `conexao.py`: psycopg2 e os helpers `consultar` (devolve DataFrame), `executar` e `inserir_lote`.
  - `dimensoes.py`, `fatos.py`: consultas SQL.
  - `schema.sql`: o esquema.
- `modelos/` — **base de modelos**: funções pandas puras, sem banco e sem Streamlit, testáveis isoladamente.
  - `relevancia.py`: **regra central**. Faz a média ponderada de adesão, interesse e engajamento (0..100); um critério sem dado tem o peso redistribuído. Também tem `ranking` e `recomendar`.
  - `tendencias.py`: `em_alta`, que compara os últimos N meses com os N anteriores.
  - `horarios.py`: `preparar`, `mapa` e `melhor_janela` (engajamento por dia e faixa de horário).
  - `plano.py`: `confianca` (forte/moderada/empate, pela vantagem do líder e pelos critérios com dado), `distribuir_posts` (corte de 75% da nota do líder; o resto é proporcional à vantagem sobre o corte), `montar` (agenda) e `em_texto`.
- `interface/` — **subsistema de diálogo** (Streamlit).
  - `app.py` registra `interface/paginas/*.py` via `st.navigation`.
  - `cache.py`: leituras de `dados` com `st.cache_data`.
  - `comum.py`: barra lateral; local e segmento ficam em `st.session_state`.
  - Detalhe: a página Perfil grava `perfil_pendente`, e `comum.barra_lateral()` aplica esse valor **antes** de criar os widgets, porque o Streamlit não permite alterar a chave de um widget já desenhado.
- `etl/` — **ingestão**.
  - `catalogo.py`: dimensões fixas, termos monitorados e perfis fictícios.
  - `extract.py`, `transform.py`, `load.py`.
  - `demo.py`: dados simulados.
  - `run_etl.py`: orquestrador. Ao fim, grava a tabela `relevancia` com os pesos padrão.
- `dados/memoria.py`: mesma interface de `dimensoes` e `fatos`, mas com dados simulados em memória. É ativado por `TRENDI_SEM_BANCO=1` e escolhido em `interface/cache.py`. Também é usado pelos testes.
- `tests/`: pytest (modelos, transform e AppTest de todas as páginas). `conftest.py` força `TRENDI_SEM_BANCO=1`.
- `scripts/init_db.py`: **recria** o esquema (DROP + CREATE) e roda o ETL em modo demo.
- `docs/der.md`: DER em Mermaid. `docs/analise-planejamento.md`: correções feitas sobre o planejamento original.

## Decisões tomadas (e por quê)

- **Identidade visual**: as cores vêm do logo (`assets/logo.png`): fundo `#0D1F3C`, teal `#2AC3B8`, laranja `#F1A25C` e texto `#F1F5FA`. O tema fica em `.streamlit/config.toml` e as constantes em `interface/comum.py`; `CORES_PLATAFORMA` fixa a mesma cor por plataforma em todos os gráficos. `assets/icone.png` é o pino recortado do logo (favicon e logo recolhido). A barra lateral usa o mesmo fundo do logo para que a imagem se funda a ela.

- `periodo_ref` é uma `DATE` com o 1º dia do mês (granularidade mensal).
- A tabela `conteudo` foi criada para guardar vídeos e estatísticas, que não tinham lugar no esboço original.
- `origem.simulado` marca os dados de demonstração. O painel avisa quando há dado simulado.
- Adesão vem de `data/adesao.csv`, porque não há API pública. Os valores atuais são **ilustrativos** (origem "Simulado"). Substitua-os por números de relatório real e troque a coluna origem.
- Local tem granularidade de país ou estado (`codigo_geo` no formato do Trends), porque nenhuma API entrega dados por cidade.
- Fontes reais só cobrem o YouTube. As demais plataformas usam dados simulados.

## Ambiente

- Python **3.10 ou superior** é obrigatório (o código usa `X | None`); o 3.14 foi testado. O venv fica em `.venv`, fora do git. Dependências em `requirements.txt`.
- macOS: o `python3` do sistema é o 3.9 e não serve, e o comando `python` não existe fora do venv.
  O autor quer que tudo seja instalado pelo **Homebrew**: `brew install python@3.14` e depois `python3.14 -m venv .venv`.
- Plugins do Claude Code usados pelo autor: i-have-adhd, visual-explainer, understand-anything e caveman. O archify ainda não foi instalado.
  O understand-anything e o hook "always-on" do i-have-adhd precisam de Node ≥ 22 e pnpm ≥ 10 (`brew install node pnpm`).
- Postgres: `docker compose up -d` (usuário, senha e banco: `trendi`). `.env` a partir de `.env.example`.
- Rodar sem banco: `TRENDI_SEM_BANCO=1 streamlit run app.py`.
- Rodar com banco: `python -m scripts.init_db` e depois `streamlit run app.py`.
- Testes: `pip install -r requirements-dev.txt && pytest -q`.

## Estado atual

- 2026-12-04: primeira versão completa (ETL real + demo, 5 páginas).
  Testada a lógica e todas as páginas com dados em memória via `streamlit.testing.v1.AppTest`, com as funções de `dados/` substituídas por mocks.
  **Ainda não testada contra um PostgreSQL real**: a máquina de desenvolvimento não tinha Postgres nem Docker.
  O ETL real (Trends/YouTube) também ainda não foi executado.
- 2026-12-04: "MVC" no pedido original era erro de digitação de **MVP**. O código foi reorganizado do MVC para a arquitetura de SAD (`dados/`, `modelos/`, `interface/`).
- 2026-12-04: revisão de lacunas. Entraram o modo sem banco (`dados/memoria.py`), a suíte pytest (14 testes), a variação mensal da nota, o texto "Como a nota é calculada", a exportação do ranking em CSV e a pasta `logs/` para o cron.
  Branches: `main` (só o README) e `development` (código). Commits em Conventional Commits, com o type em inglês e a descrição em pt-BR.
- 2026-12-04: cadastro de usuário removido. Entraram perfis fictícios pré-carregados (coluna `usuario.pagina`) e o modo demo virou o padrão (`--real` para as APIs).
- 2026-12-04: identidade visual do logo aplicada (tema em `.streamlit/config.toml`, `assets/logo.png` e `assets/icone.png`, `st.logo` no lugar do título "Trendi", cores fixas por plataforma, ajustes de hover, datas e valores vazios nas tabelas).
  Os 14 testes passam e o servidor sobe. **Falta o autor validar visualmente o novo tema no navegador** (reiniciar o `streamlit run` para recarregar o `config.toml`).
- 2026-12-04: setup no MacBook do autor (Python 3.14, Node e pnpm via Homebrew; sem Docker). Os 14 testes passam e o app roda no modo sem banco.
  O `requirements-dev.txt` passou a incluir `-r requirements.txt`, e o README ganhou a nota sobre a versão do Python.
  `.claude/launch.json` sobe o app no painel de navegador do app Claude desktop.
  O autor anotou mudanças para fazer depois. Pergunte quais são no início da próxima sessão.
  O `/understand` (understand-anything) ainda não foi executado no projeto.
- 2026-12-06: README reescrito (arquitetura explicada pelo modelo de Sprague e Carlson, diagrama Mermaid). A main recebe só o README.
  Página Onde investir: ícones SVG próprios das plataformas (`assets/plataformas/`, `comum.ICONES_PLATAFORMA`) nos cartões, no gráfico e na tabela;
  🏆/🥈/🥉 para os três primeiros. Um CSS em `painel.py` impede que o Streamlit corte com reticências o nome no rótulo do `st.metric` quando há imagem.
- 2026-12-06: página Tendências reorganizada. No topo fica uma frase objetiva com o N de meses num slider ao lado; abaixo, uma nuvem de palavras
  (pacote `wordcloud`, imagem com fundo transparente e fonte DejaVu Sans do matplotlib) e depois os gráficos.
  Cada segmento passou de 4 para 12 assuntos. O Trends real é consultado em lotes de 5 com termo-âncora (`extract.google_trends`), mas isso ainda não foi executado contra a API.
  Tendências e Quando postar listam as plataformas na ordem do ranking de Onde investir, com 🏆/🥈/🥉 (`comum.radio_plataformas`).
  Os pesos do what-if ficam em `st.session_state["pesos"]`, porque o Streamlit apaga o estado dos widgets ao trocar de página. Assim, valem nas três páginas.
  Atenção: mudanças em `interface/comum.py` exigem reiniciar o `streamlit run`, porque só as páginas recarregam sozinhas.
- 2026-12-09: o objetivo final é um **vídeo de demonstração de 6 a 10 minutos**. Testar com PostgreSQL real deixou de ser necessário.
  Para dar valor agregado claro ao MVP, entraram a página **Plano da semana** (`interface/paginas/plano.py` + `modelos/plano.py`) e o **grau de confiança** da recomendação (`comum.aviso_confianca`), mostrado em Onde investir e no Plano.
  O plano usa `comum.ranking_atual`, que respeita os pesos do what-if. São 18 testes.
- 2026-12-11: **v1.0.0 lançada**. A `development` foi mesclada na `main` (merge `0a4c0ba`), com tag `v1.0.0` e release no GitHub.
  A partir daqui, a `main` deixa de receber só o README: ela guarda as versões lançadas, e o desenvolvimento continua na `development`.
  A `main` tem regra de proteção ("Changes must be made through a pull request"). O push direto passou porque o autor tem permissão de contornar a regra; o ideal é usar PR nas próximas versões.

## Próximos passos

0. Validar no navegador a página Plano da semana e o aviso de confiança.
1. (Opcional, fora do escopo do vídeo) Subir o Postgres, rodar `python -m scripts.init_db` e validar SQL e telas de ponta a ponta.
2. (Opcional) Obter `YOUTUBE_API_KEY` e testar `python -m etl.run_etl --real`.
3. Preencher `data/adesao.csv` com dados de relatório real (ex.: DataReportal / Digital Brazil).
4. Lacuna conhecida: a tabela `relevancia` é gravada pelo ETL, mas a interface não a lê (o painel recalcula com os pesos do gestor). Ela serve de histórico e para consultas SQL.
5. Lacuna conhecida: depois de rodar `--real`, as ocorrências do YouTube vêm do Trends e as das outras plataformas continuam simuladas.
