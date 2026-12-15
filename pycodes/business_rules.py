"""Regras comerciais compartilhadas pelo gerador, ETL e simulador."""


MULTIPLICADORES_TRAILER = {
    "dry van": 0.83,
    "flatbed": 1.30,
    "reefer": 1.10,
}

MULTIPLICADORES_ROTA = {
    "otr": 1.20,
    "regional": 0.90,
    "local": 0.65,
}

MAPEAMENTO_REGIOES = {
    "CA": "West", "OR": "West", "WA": "West", "AK": "West", "HI": "West", "NV": "West", "ID": "West", "UT": "West", "MT": "West", "WY": "West", "CO": "West",
    "AZ": "Southwest", "NM": "Southwest", "TX": "Southwest", "OK": "Southwest",
    "IL": "Midwest", "IN": "Midwest", "MI": "Midwest", "OH": "Midwest", "WI": "Midwest", "IA": "Midwest", "KS": "Midwest", "MN": "Midwest", "MO": "Midwest", "NE": "Midwest", "ND": "Midwest", "SD": "Midwest",
    "CT": "Northeast", "ME": "Northeast", "MA": "Northeast", "NH": "Northeast", "NJ": "Northeast", "NY": "Northeast", "PA": "Northeast", "RI": "Northeast", "VT": "Northeast", "DE": "Northeast", "MD": "Northeast",
    "AL": "Southeast", "FL": "Southeast", "GA": "Southeast", "KY": "Southeast", "MS": "Southeast", "NC": "Southeast", "SC": "Southeast", "TN": "Southeast", "VA": "Southeast", "WV": "Southeast", "AR": "Southeast", "LA": "Southeast",
}

ESTADOS_NAO_ATENDIDOS = {"AK", "HI"}


def calcular_mes_evolucao(dias_atras):
    """Converte dias antes da data atual em mês da janela simulada de 12 meses."""
    return max(0.0, min(12.0, (360.0 - float(dias_atras)) / 30.0))


def calcular_previsao_ganho(milhas, trailer, rota, folgas):
    """Calcula o ganho previsto conforme a regra financeira do gerador real."""
    trailer_key = str(trailer).strip().casefold()
    rota_key = str(rota).strip().casefold()

    if trailer_key not in MULTIPLICADORES_TRAILER:
        raise ValueError("Tipo de trailer desconhecido: {}".format(trailer))
    if rota_key not in MULTIPLICADORES_ROTA:
        raise ValueError("Rota desconhecida: {}".format(rota))

    valor = (
        float(milhas)
        * MULTIPLICADORES_TRAILER[trailer_key]
        * MULTIPLICADORES_ROTA[rota_key]
        * (1.0 - (float(folgas) * 0.05))
        * 1.20
    )
    return round(valor, 2)


def calcular_probabilidade_qualificacao(
    anos_cdl,
    estado,
    empregado,
    expectativa_ganho,
    previsao_ganho,
    mes_evolucao,
):
    """Aplica elegibilidade, relação financeira e ajustes temporais e regionais."""
    estado_key = str(estado).strip().upper()
    anos_cdl = int(anos_cdl)

    if anos_cdl < 1 or anos_cdl > 30 or estado_key in ESTADOS_NAO_ATENDIDOS:
        return 0.0

    if float(expectativa_ganho) <= 0:
        probabilidade = 0.0
    else:
        razao_financeira = float(previsao_ganho) / float(expectativa_ganho)
        if razao_financeira <= 0.5:
            probabilidade = 0.0
        elif razao_financeira <= 1.0:
            probabilidade = razao_financeira - 0.5
        elif razao_financeira < 2.0:
            probabilidade = 0.5 * razao_financeira
        else:
            probabilidade = 1.0

    if probabilidade > 0:
        if not bool(empregado):
            probabilidade = min(1.0, probabilidade + 0.20)

        mes = max(0.0, min(12.0, float(mes_evolucao)))
        regiao = MAPEAMENTO_REGIOES.get(estado_key, "Outro")

        if mes <= 4.0:
            fator_fase_1 = mes / 4.0
            ajuste_tempo = 0.14 - (0.26 * fator_fase_1)
            if regiao in ("West", "Southwest"):
                ajuste_regiao = 0.12 * (1.0 - 0.5 * fator_fase_1)
            elif regiao in ("Midwest", "Southeast"):
                ajuste_regiao = -0.06
            else:
                ajuste_regiao = 0.0
        elif mes <= 6.0:
            fator_equilibrio = (mes - 4.0) / 2.0
            ajuste_tempo = -0.12 * (1.0 - fator_equilibrio)
            if regiao in ("West", "Southwest"):
                ajuste_regiao = 0.06 * (1.0 - fator_equilibrio)
            elif regiao in ("Midwest", "Southeast"):
                ajuste_regiao = -0.06 * (1.0 - fator_equilibrio)
            else:
                ajuste_regiao = 0.0
        else:
            fator_fase_3 = (mes - 6.0) / 6.0
            ajuste_tempo = 0.15 * fator_fase_3
            if regiao in ("Midwest", "Southeast"):
                ajuste_regiao = 0.16 * fator_fase_3
            elif regiao in ("West", "Southwest"):
                ajuste_regiao = -0.06 * fator_fase_3
            else:
                ajuste_regiao = 0.0

        probabilidade = max(0.02, min(1.0, probabilidade + ajuste_tempo + ajuste_regiao))

    return probabilidade


def qualificar_lead(
    anos_cdl,
    estado,
    empregado,
    expectativa_ganho,
    previsao_ganho,
    mes_evolucao,
    sorteio,
):
    """Retorna o resultado binário usando sorteio externo para permitir reprodução."""
    sorteio = float(sorteio)
    if sorteio < 0.0 or sorteio >= 1.0:
        raise ValueError("O sorteio deve estar no intervalo [0, 1).")

    probabilidade = calcular_probabilidade_qualificacao(
        anos_cdl=anos_cdl,
        estado=estado,
        empregado=empregado,
        expectativa_ganho=expectativa_ganho,
        previsao_ganho=previsao_ganho,
        mes_evolucao=mes_evolucao,
    )
    return sorteio < probabilidade
