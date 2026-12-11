# Análise do planejamento inicial

Revisão dos slides de arquitetura e do esboço do banco. Cada item diz o que mudou e por quê.

## 1. Arquitetura (slides)

A estrutura em quatro etapas (APIs → ETL → PostgreSQL → Streamlit) foi mantida. Ajustes:

| Ponto | Problema | Decisão |
|---|---|---|
| Google Trends | Não existe API pública estável. A biblioteca `pytrends` não é oficial, foi arquivada e recebe bloqueio HTTP 429 com frequência. | Mantida, com novas tentativas e pausa entre chamadas. O **modo demo** (dados simulados) é o padrão, para a apresentação não depender da internet; a coleta real é opcional (`--real`). |
| Granularidade de local | A API do YouTube filtra só por **país** (`regionCode`). O Trends chega a **estado** (`BR-SE`), não a cidade. | `local` passa a ter `codigo_geo`, e `cidade` vira opcional. `conteudo` (vídeos) não tem local. |
| "Popularidade" do Trends | O valor é **relativo** (0–100) dentro de cada consulta, não é volume absoluto. | Termos do mesmo segmento são consultados em lotes de 5 que repetem um termo-âncora; cada lote é reescalado pela âncora para ficar comparável aos outros. |
| Plataformas | Só o YouTube tem dados por API. Instagram, TikTok, Facebook e LinkedIn não têm fonte aberta. | A adesão vem de `data/adesao.csv`, que pode ser preenchido com números de relatórios públicos. Os demais dados dessas plataformas são simulados e marcados como tal. |
| Cota do YouTube | `search.list` custa 100 unidades (limite: 10.000/dia). | 60 termos (12 por segmento) × 1 busca = ~6.000 unidades por execução. Cron semanal. |
| Usuários | Cadastro e login não agregam ao objetivo da disciplina. | Sem cadastro: perfis **fictícios** pré-carregados (`etl/catalogo.py`). O gestor escolhe um perfil, que define o local e o segmento. |
| Organização do código | Os slides não mostravam como o código se organiza. | Componentes do SAD de Sprague e Carlson: `dados/` (SQL), `modelos/` (regras de decisão em pandas puro) e `interface/` (diálogo, Streamlit), mais o pipeline `etl/`. Assim as regras são testadas sem banco nem tela. |

## 2. Banco de dados (esboço)

| Item do esboço | Problema | Correção |
|---|---|---|
| Ocorrência: `id_ocorrência` | Atributo duplicado; pela seta, o certo é a FK para origem. | Trocado por `id_origem`. |
| Seta adesão ↔ ocorrência (1:n) | Não há relação real entre as duas. A ocorrência se liga a `local`. | Removida. |
| Origem: `periodo_ref` | O período é do dado coletado, não da fonte. | `origem` passa a ser `nome`, `descricao` e `simulado`. O período fica nos fatos. |
| Adesão sem origem | Não se sabe de onde veio a porcentagem. | `adesao.id_origem` adicionado. |
| Estatísticas do YouTube | Views, likes e comentários (slide 2) não tinham tabela. | Nova tabela **`conteudo`**. Ela permite medir o engajamento e o melhor horário para postar. |
| `periodo_ref` sem tipo | Texto livre gera inconsistência. | `DATE`, sempre o 1º dia do mês. |
| Sem restrições | Era possível ter duplicatas e valores fora de escala. | `UNIQUE` nas combinações naturais. `CHECK 0..100` em porcentagem, popularidade e pontuação. `email` único. |
| Relevância | É dado **derivado**: a forma de cálculo não estava definida. | Fórmula documentada em `modelos/relevancia.py`. O ETL grava a relevância com os pesos padrão, e o painel recalcula com os pesos escolhidos pelo gestor. |

## 3. Modelo de decisão (o "S" de SAD)

O sistema responde a três perguntas do gestor:

1. **Onde investir?** Faz o ranking de plataformas por relevância:
   `relevância = (w₁·adesão + w₂·interesse + w₃·engajamento) / (w₁ + w₂ + w₃)`.
   Os pesos são ajustáveis na tela (análise *what-if*). Um critério sem dado é ignorado e o peso dele é redistribuído.
2. **Sobre o que falar?** Mostra os assuntos do segmento em alta: a média dos últimos N meses comparada à dos N meses anteriores.
3. **Quando postar?** Mostra um mapa de calor do engajamento mediano por dia da semana e faixa de horário.

Pela classificação de Power, o Trendi é ao mesmo tempo **orientado a dados** (consultas sobre fatos coletados pelo ETL) e **orientado a modelos** (pontuação ponderada com simulação de pesos).
