"""Modelo 'plano da semana': junta as três análises numa decisão pronta.

Entradas: o ranking de relevância (onde investir), os assuntos em alta (sobre o que falar)
e o mapa de engajamento por dia/horário (quando postar) de cada plataforma.
Saída: quantos posts fazer em cada plataforma, em qual dia/horário e sobre qual assunto.
"""
import pandas as pd

from modelos.horarios import DIAS_SEMANA

# Diferença de pontos entre o 1º e o 2º colocados que define a força da recomendação.
DIFERENCA_FORTE = 10.0
DIFERENCA_MODERADA = 4.0
# Fração da nota do líder abaixo da qual a plataforma não recebe posts no plano.
CORTE = 0.75


def confianca(ranking: pd.DataFrame) -> tuple[str, str]:
    """(nível, explicação) da recomendação: 'forte', 'moderada' ou 'empate'.

    Considera a vantagem do líder sobre o 2º colocado e quantos critérios do líder têm dado.
    """
    if ranking.empty:
        return "empate", "Sem dados para avaliar a recomendação."
    lider = ranking.iloc[0]
    notas = [c for c in ("nota_adesao", "nota_interesse", "nota_engajamento") if c in ranking]
    com_dado = int(lider[notas].notna().sum()) if notas else 0
    base = f"A nota de {lider['plataforma']} usa {com_dado} de {len(notas)} critérios."

    if len(ranking) == 1:
        return "moderada", f"Só há uma plataforma com dados. {base}"
    segundo = ranking.iloc[1]
    diferenca = float(lider["pontuacao"] - segundo["pontuacao"])
    if diferenca >= DIFERENCA_FORTE:
        nivel = "forte"
    elif diferenca >= DIFERENCA_MODERADA:
        nivel = "moderada"
    else:
        nivel = "empate"
    if nivel == "forte" and com_dado < len(notas):
        nivel = "moderada"  # falta dado: a vantagem pode não se sustentar

    if nivel == "empate":
        texto = (f"Empate técnico: {lider['plataforma']} está só {diferenca:.1f} pontos à frente de "
                 f"{segundo['plataforma']}. Vale dividir o esforço entre as duas.")
    else:
        texto = (f"{lider['plataforma']} está {diferenca:.1f} pontos à frente de "
                 f"{segundo['plataforma']}.")
    return nivel, f"{texto} {base}"


def distribuir_posts(ranking: pd.DataFrame, total: int, corte: float = CORTE) -> pd.DataFrame:
    """Divide `total` posts entre as plataformas que valem o esforço.

    Plataformas com nota abaixo de `corte` x nota do líder ficam de fora. Entre as demais,
    os posts são proporcionais à vantagem de cada uma sobre esse piso. Assim, um líder
    destacado concentra quase tudo, e um empate divide os posts. O método dos maiores
    restos garante que a soma seja exatamente `total`.
    """
    if ranking.empty or total <= 0:
        return pd.DataFrame(columns=["plataforma", "pontuacao", "posts"])
    df = ranking[["plataforma", "pontuacao"]].reset_index(drop=True)
    piso = corte * df["pontuacao"].max()
    peso = (df["pontuacao"] - piso).clip(lower=0)
    if peso.sum() == 0:  # todas com nota zero: tudo no líder
        peso.iloc[0] = 1.0
    cota = peso / peso.sum() * total
    df["posts"] = cota.astype(int)
    sobra = total - int(df["posts"].sum())
    for i in (cota - df["posts"]).sort_values(ascending=False).index[:sobra]:
        df.loc[i, "posts"] += 1
    return df[df["posts"] > 0].reset_index(drop=True)


def _janelas(mapa: pd.DataFrame, n: int) -> list[tuple[str, str, float]]:
    """As n melhores células (dia, faixa, engajamento), preferindo dias diferentes."""
    if mapa is None or mapa.empty or n <= 0:
        return []
    celulas = mapa.stack().dropna().sort_values(ascending=False)
    escolhidas, dias = [], set()
    for (dia, faixa), valor in celulas.items():  # 1ª passada: um post por dia
        if dia not in dias:
            escolhidas.append((dia, faixa, float(valor)))
            dias.add(dia)
    for (dia, faixa), valor in celulas.items():  # mais posts que dias: repete dias
        if (dia, faixa, float(valor)) not in escolhidas:
            escolhidas.append((dia, faixa, float(valor)))
    return escolhidas[:n]


def _assuntos(alta: pd.DataFrame, n: int) -> list[tuple[str, float]]:
    """n assuntos (nome, crescimento %): primeiro os em alta; se faltarem, repete do início."""
    if alta is None or alta.empty or n <= 0:
        return []
    subindo = alta[alta["crescimento_%"] > 0]
    fonte = subindo if not subindo.empty else alta.sort_values("atual", ascending=False)
    lista = list(zip(fonte["tendencia"], fonte["crescimento_%"]))
    return [lista[i % len(lista)] for i in range(n)]


def montar(distribuicao: pd.DataFrame, assuntos_em_alta: dict[str, pd.DataFrame],
           mapas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Uma linha por post: dia, faixa, plataforma, assunto, crescimento % e engajamento esperado.

    assuntos_em_alta: plataforma -> saída de tendencias.em_alta.
    mapas: plataforma -> saída de horarios.mapa.
    """
    linhas = []
    for item in distribuicao.itertuples():
        janelas = _janelas(mapas.get(item.plataforma), item.posts)
        assuntos = _assuntos(assuntos_em_alta.get(item.plataforma), item.posts)
        for i in range(item.posts):
            dia, faixa, engaj = janelas[i] if i < len(janelas) else (None, None, float("nan"))
            assunto, cresc = assuntos[i] if i < len(assuntos) else (None, float("nan"))
            linhas.append((dia, faixa, item.plataforma, assunto, cresc, engaj))
    plano = pd.DataFrame(linhas, columns=["dia", "faixa", "plataforma", "assunto",
                                          "crescimento_%", "engajamento_%"])
    plano["dia"] = pd.Categorical(plano["dia"], categories=DIAS_SEMANA, ordered=True)
    return plano.sort_values(["dia", "faixa"], na_position="last").reset_index(drop=True)


def em_texto(plano: pd.DataFrame) -> str:
    """Plano em texto simples, uma linha por post, para copiar ou baixar."""
    linhas = []
    for p in plano.to_dict("records"):
        quando = f"{p['dia']} {p['faixa']}" if pd.notna(p["dia"]) else "Dia livre"
        assunto = p["assunto"] if pd.notna(p["assunto"]) else "assunto livre"
        cresc = f" (+{p['crescimento_%']:.0f}% em popularidade)" if p["crescimento_%"] > 0 else ""
        linhas.append(f"{quando} · {p['plataforma']} · {assunto}{cresc}")
    return "\n".join(linhas)
