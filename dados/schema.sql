-- =====================================================================
-- Trendi - Sistema de Apoio à Decisão para marketing em redes sociais
-- Esquema relacional (PostgreSQL)
--
-- Convenções:
--   * periodo_ref é sempre o 1º dia do mês de referência (granularidade mensal).
--   * Valores de popularidade/adesão/pontuação ficam na escala 0..100.
--   * Toda linha de fato (adesao, ocorrencia, conteudo) aponta para a origem
--     do dado, para que o gestor saiba o que é real e o que é simulado.
-- =====================================================================

DROP TABLE IF EXISTS relevancia, conteudo, ocorrencia, adesao, tendencia,
                     usuario, origem, plataforma, segmento, local CASCADE;

-- ---------------------------------------------------------------------
-- Dimensões
-- ---------------------------------------------------------------------
CREATE TABLE local (
    id          SERIAL PRIMARY KEY,
    nome        VARCHAR(100) NOT NULL,
    pais        CHAR(2)      NOT NULL DEFAULT 'BR',
    estado      CHAR(2),                       -- UF; NULL = país inteiro
    cidade      VARCHAR(100),                  -- opcional: as APIs não chegam a cidade
    codigo_geo  VARCHAR(10)  NOT NULL UNIQUE   -- código do Google Trends: 'BR', 'BR-SE'
);

CREATE TABLE segmento (
    id         SERIAL PRIMARY KEY,
    nome       VARCHAR(80) NOT NULL UNIQUE,
    descricao  TEXT
);

CREATE TABLE plataforma (
    id    SERIAL PRIMARY KEY,
    nome  VARCHAR(50) NOT NULL UNIQUE
);

-- Fonte do dado (antes "Origem - id, fonte, periodo_ref").
-- periodo_ref saiu daqui: o período pertence ao fato, não à fonte.
CREATE TABLE origem (
    id         SERIAL PRIMARY KEY,
    nome       VARCHAR(80) NOT NULL UNIQUE,    -- 'YouTube Data API v3', 'Google Trends', 'Simulado'
    descricao  TEXT,
    simulado   BOOLEAN NOT NULL DEFAULT FALSE
);

-- Perfis fictícios pré-carregados pelo ETL (etl/catalogo.py); não há cadastro pela interface.
CREATE TABLE usuario (
    id           SERIAL PRIMARY KEY,
    nome         VARCHAR(100) NOT NULL,
    email        VARCHAR(150) NOT NULL UNIQUE,
    pagina       VARCHAR(100) NOT NULL,         -- página/perfil que o gestor administra
    id_local     INT NOT NULL REFERENCES local(id),
    id_segmento  INT NOT NULL REFERENCES segmento(id),
    criado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Assunto (termo de busca) ligado a um segmento.
CREATE TABLE tendencia (
    id           SERIAL PRIMARY KEY,
    nome         VARCHAR(100) NOT NULL,
    descricao    TEXT,
    id_segmento  INT NOT NULL REFERENCES segmento(id),
    UNIQUE (nome, id_segmento)
);

-- ---------------------------------------------------------------------
-- Fatos
-- ---------------------------------------------------------------------

-- % de pessoas que usam a plataforma no local/período.
CREATE TABLE adesao (
    id             SERIAL PRIMARY KEY,
    periodo_ref    DATE NOT NULL,
    porcentagem    NUMERIC(5,2) NOT NULL CHECK (porcentagem BETWEEN 0 AND 100),
    id_plataforma  INT NOT NULL REFERENCES plataforma(id),
    id_local       INT NOT NULL REFERENCES local(id),
    id_origem      INT NOT NULL REFERENCES origem(id),
    UNIQUE (id_plataforma, id_local, periodo_ref)
);

-- Popularidade de uma tendência numa plataforma/local/período.
CREATE TABLE ocorrencia (
    id             SERIAL PRIMARY KEY,
    periodo_ref    DATE NOT NULL,
    popularidade   NUMERIC(5,2) NOT NULL CHECK (popularidade BETWEEN 0 AND 100),
    id_tendencia   INT NOT NULL REFERENCES tendencia(id),
    id_plataforma  INT NOT NULL REFERENCES plataforma(id),
    id_local       INT NOT NULL REFERENCES local(id),
    id_origem      INT NOT NULL REFERENCES origem(id),
    coletado_em    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id_tendencia, id_plataforma, id_local, periodo_ref)
);

-- Publicações coletadas (vídeos do YouTube). Novidade em relação ao esboço:
-- sem esta tabela as estatísticas de views/likes/comentários não tinham onde morar.
-- Não tem id_local: a API do YouTube só filtra por país.
CREATE TABLE conteudo (
    id             SERIAL PRIMARY KEY,
    id_externo     VARCHAR(64) NOT NULL,       -- id do vídeo na plataforma
    titulo         TEXT NOT NULL,
    canal          VARCHAR(150),
    publicado_em   TIMESTAMPTZ NOT NULL,
    visualizacoes  BIGINT NOT NULL DEFAULT 0,
    curtidas       BIGINT NOT NULL DEFAULT 0,
    comentarios    BIGINT NOT NULL DEFAULT 0,
    id_tendencia   INT NOT NULL REFERENCES tendencia(id),
    id_plataforma  INT NOT NULL REFERENCES plataforma(id),
    id_origem      INT NOT NULL REFERENCES origem(id),
    coletado_em    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id_plataforma, id_externo)
);

-- Pontuação calculada pelo SAD (dado derivado, gravado pelo ETL com os pesos padrão).
CREATE TABLE relevancia (
    id             SERIAL PRIMARY KEY,
    periodo_ref    DATE NOT NULL,
    pontuacao      NUMERIC(5,2) NOT NULL CHECK (pontuacao BETWEEN 0 AND 100),
    id_local       INT NOT NULL REFERENCES local(id),
    id_plataforma  INT NOT NULL REFERENCES plataforma(id),
    id_segmento    INT NOT NULL REFERENCES segmento(id),
    calculado_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id_local, id_plataforma, id_segmento, periodo_ref)
);

CREATE INDEX idx_ocorrencia_busca ON ocorrencia (id_local, id_plataforma, periodo_ref);
CREATE INDEX idx_conteudo_tendencia ON conteudo (id_tendencia);
