# Diagrama entidade-relacionamento (revisado)

Fonte da verdade: [`dados/schema.sql`](../dados/schema.sql). O GitHub renderiza o diagrama abaixo.

- **Dimensões**: `local`, `segmento`, `plataforma`, `origem` (fonte do dado; `simulado` marca dados de demonstração) e `tendencia` (assunto monitorado de um segmento).
- **Fatos**: `adesao` (% de uso da plataforma no local), `ocorrencia` (popularidade de um assunto no mês) e `conteudo` (vídeos com visualizações, curtidas e comentários).
- **Derivada**: `relevancia`, a nota calculada pelo ETL com os pesos padrão. Serve de histórico; o painel recalcula com os pesos do gestor.
- `usuario` guarda os perfis fictícios de gestores. Não há cadastro.
- `periodo_ref` é sempre o 1º dia do mês.

```mermaid
erDiagram
    LOCAL      ||--o{ USUARIO     : "localiza"
    SEGMENTO   ||--o{ USUARIO     : "atua em"
    SEGMENTO   ||--o{ TENDENCIA   : "agrupa"
    PLATAFORMA ||--o{ ADESAO      : ""
    LOCAL      ||--o{ ADESAO      : ""
    ORIGEM     ||--o{ ADESAO      : "fornece"
    TENDENCIA  ||--o{ OCORRENCIA  : ""
    PLATAFORMA ||--o{ OCORRENCIA  : ""
    LOCAL      ||--o{ OCORRENCIA  : ""
    ORIGEM     ||--o{ OCORRENCIA  : "fornece"
    TENDENCIA  ||--o{ CONTEUDO    : ""
    PLATAFORMA ||--o{ CONTEUDO    : ""
    ORIGEM     ||--o{ CONTEUDO    : "fornece"
    LOCAL      ||--o{ RELEVANCIA  : ""
    PLATAFORMA ||--o{ RELEVANCIA  : ""
    SEGMENTO   ||--o{ RELEVANCIA  : ""

    LOCAL {
        int id PK
        varchar nome
        char pais
        char estado
        varchar cidade
        varchar codigo_geo UK
    }
    SEGMENTO {
        int id PK
        varchar nome UK
        text descricao
    }
    PLATAFORMA {
        int id PK
        varchar nome UK
    }
    ORIGEM {
        int id PK
        varchar nome UK
        text descricao
        bool simulado
    }
    USUARIO {
        int id PK
        varchar nome
        varchar email UK
        varchar pagina
        int id_local FK
        int id_segmento FK
    }
    TENDENCIA {
        int id PK
        varchar nome
        text descricao
        int id_segmento FK
    }
    ADESAO {
        int id PK
        date periodo_ref
        numeric porcentagem
        int id_plataforma FK
        int id_local FK
        int id_origem FK
    }
    OCORRENCIA {
        int id PK
        date periodo_ref
        numeric popularidade
        int id_tendencia FK
        int id_plataforma FK
        int id_local FK
        int id_origem FK
    }
    CONTEUDO {
        int id PK
        varchar id_externo
        text titulo
        timestamptz publicado_em
        bigint visualizacoes
        bigint curtidas
        bigint comentarios
        int id_tendencia FK
        int id_plataforma FK
        int id_origem FK
    }
    RELEVANCIA {
        int id PK
        date periodo_ref
        numeric pontuacao
        int id_local FK
        int id_plataforma FK
        int id_segmento FK
    }
```
