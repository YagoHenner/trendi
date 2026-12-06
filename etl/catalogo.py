"""Dados de referência (dimensões). Editar aqui para mudar locais, segmentos e assuntos monitorados."""

LOCAIS = [
    # nome, pais, estado, codigo_geo (Google Trends)
    ("Brasil", "BR", None, "BR"),
    ("Sergipe", "BR", "SE", "BR-SE"),
    ("Bahia", "BR", "BA", "BR-BA"),
    ("São Paulo", "BR", "SP", "BR-SP"),
    ("Rio de Janeiro", "BR", "RJ", "BR-RJ"),
]

PLATAFORMAS = ["YouTube", "Instagram", "TikTok", "Facebook", "LinkedIn"]

ORIGENS = [
    # nome, descricao, simulado
    ("YouTube Data API v3", "Vídeos e estatísticas (views, likes, comentários).", False),
    ("Google Trends", "Interesse de busca relativo (0-100), propriedade YouTube.", False),
    ("Simulado", "Dados gerados para demonstração; não representam medições reais.", True),
]

# Assuntos monitorados por segmento. O Google Trends compara no máximo 5 termos por consulta;
# com mais termos, o ETL consulta em lotes que repetem o primeiro termo como âncora (veja extract.google_trends).
# Cota do YouTube: 100 unidades por termo e execução (60 termos = 6.000 de 10.000/dia).
SEGMENTOS = {
    "Moda": ("Vestuário, acessórios e estilo.", [
        "moda feminina", "brechó", "moda praia", "tênis", "moda plus size", "moda masculina",
        "look do dia", "bolsa", "jeans", "moda sustentável", "maquiagem", "bijuteria",
    ]),
    "Gastronomia": ("Restaurantes, receitas e alimentação.", [
        "receita fácil", "air fryer", "confeitaria", "comida vegana", "marmita fit", "churrasco",
        "café", "pão caseiro", "comida japonesa", "doces", "drinks", "lanche rápido",
    ]),
    "Tecnologia": ("Produtos, serviços e conteúdo de tecnologia.", [
        "inteligência artificial", "celular", "programação", "games", "notebook", "segurança digital",
        "chatgpt", "python", "smartwatch", "setup gamer", "criptomoedas", "carro elétrico",
    ]),
    "Fitness": ("Academias, treinos e vida saudável.", [
        "treino em casa", "dieta", "corrida", "pilates", "musculação", "crossfit",
        "yoga", "jejum intermitente", "creatina", "hipertrofia", "alongamento", "beach tennis",
    ]),
    "Educação": ("Cursos, escolas e preparatórios.", [
        "enem", "concurso público", "inglês", "curso online", "vestibular", "redação",
        "faculdade ead", "matemática", "bolsa de estudos", "intercâmbio", "oratória", "espanhol",
    ]),
}

# Perfis FICTÍCIOS de gestores (domínio example.com é reservado para exemplos).
PERFIS = [
    # nome, email, página, segmento, codigo_geo do local
    ("Clara Menezes", "clara@example.com", "Ateliê Maré", "Moda", "BR-SE"),
    ("Rafael Lima", "rafael@example.com", "Sabor de Casa", "Gastronomia", "BR-BA"),
    ("Júlia Andrade", "julia@example.com", "Byte Nordeste", "Tecnologia", "BR"),
    ("Marcos Teixeira", "marcos@example.com", "Movimenta Studio", "Fitness", "BR-SP"),
    ("Beatriz Souza", "beatriz@example.com", "Aprova Já", "Educação", "BR-RJ"),
]

# Plataforma alimentada por cada fonte real.
PLATAFORMA_YOUTUBE = "YouTube"
