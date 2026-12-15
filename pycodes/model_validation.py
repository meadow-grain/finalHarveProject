"""Helpers for time-aware model evaluation and threshold selection."""

import math

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
)


def dividir_temporalmente(
    dados,
    coluna_data="criado_em",
    proporcao_treino=0.70,
    proporcao_validacao=0.15,
):
    """Returns chronological train, validation, and test partitions."""
    if coluna_data not in dados.columns:
        raise ValueError("Coluna temporal ausente: {}".format(coluna_data))
    if not 0 < proporcao_treino < 1 or not 0 < proporcao_validacao < 1:
        raise ValueError("As proporções de treino e validação devem estar entre 0 e 1.")
    if proporcao_treino + proporcao_validacao >= 1:
        raise ValueError("As proporções devem reservar dados para o teste.")

    ordenados = dados.copy()
    ordenados[coluna_data] = pd.to_datetime(ordenados[coluna_data], errors="coerce", utc=True)
    ordenados = (
        ordenados.dropna(subset=[coluna_data])
        .sort_values(coluna_data, kind="mergesort")
        .reset_index(drop=True)
    )

    quantidade = len(ordenados)
    if quantidade < 20:
        raise ValueError("São necessários pelo menos 20 registros com data válida.")

    fim_treino = int(quantidade * proporcao_treino)
    fim_validacao = int(quantidade * (proporcao_treino + proporcao_validacao))
    if fim_treino < 1 or fim_validacao <= fim_treino or fim_validacao >= quantidade:
        raise ValueError("A divisão temporal não produziu três conjuntos válidos.")

    return {
        "treino": ordenados.iloc[:fim_treino].copy(),
        "validacao": ordenados.iloc[fim_treino:fim_validacao].copy(),
        "teste": ordenados.iloc[fim_validacao:].copy(),
    }


def selecionar_limiar_f1(y_verdadeiro, probabilidades):
    """Selects validation threshold by F1, then precision, then higher threshold."""
    y_verdadeiro = list(y_verdadeiro)
    probabilidades = [float(probabilidade) for probabilidade in probabilidades]
    if len(y_verdadeiro) != len(probabilidades) or not y_verdadeiro:
        raise ValueError("Rótulos e probabilidades precisam ter o mesmo tamanho não nulo.")
    if len(set(y_verdadeiro)) < 2:
        raise ValueError("A validação precisa conter as duas classes.")
    if any(not math.isfinite(p) or p < 0.0 or p > 1.0 for p in probabilidades):
        raise ValueError("As probabilidades devem ser finitas e estar entre 0 e 1.")

    melhor = None
    for passo in range(5, 96):
        limiar = passo / 100.0
        previsoes = [int(probabilidade >= limiar) for probabilidade in probabilidades]
        metricas = {
            "precisao": precision_score(y_verdadeiro, previsoes, zero_division=0),
            "recall": recall_score(y_verdadeiro, previsoes, zero_division=0),
            "f1": f1_score(y_verdadeiro, previsoes, zero_division=0),
        }
        candidato = (metricas["f1"], metricas["precisao"], limiar, metricas)
        if melhor is None or candidato[:3] > melhor[:3]:
            melhor = candidato

    return melhor[2], melhor[3]


def avaliar_probabilidades(y_verdadeiro, probabilidades, limiar):
    """Evaluates binary probabilities at a fixed threshold."""
    y_verdadeiro = list(y_verdadeiro)
    probabilidades = [float(probabilidade) for probabilidade in probabilidades]
    if len(y_verdadeiro) != len(probabilidades) or not y_verdadeiro:
        raise ValueError("Rótulos e probabilidades precisam ter o mesmo tamanho não nulo.")
    if not 0.0 <= float(limiar) <= 1.0:
        raise ValueError("O limiar deve estar entre 0 e 1.")

    previsoes = [int(probabilidade >= limiar) for probabilidade in probabilidades]
    duas_classes = len(set(y_verdadeiro)) == 2
    if duas_classes:
        precisao_curva, recall_curva, _ = precision_recall_curve(y_verdadeiro, probabilidades)
        curva_precision = precisao_curva.tolist()
        curva_recall = recall_curva.tolist()
    else:
        curva_precision = None
        curva_recall = None

    return {
        "acuracia": accuracy_score(y_verdadeiro, previsoes),
        "precisao": precision_score(y_verdadeiro, previsoes, zero_division=0),
        "recall": recall_score(y_verdadeiro, previsoes, zero_division=0),
        "f1": f1_score(y_verdadeiro, previsoes, zero_division=0),
        "average_precision": (
            average_precision_score(y_verdadeiro, probabilidades) if duas_classes else None
        ),
        "curva_precision": curva_precision,
        "curva_recall": curva_recall,
        "balanced_accuracy": (
            balanced_accuracy_score(y_verdadeiro, previsoes) if duas_classes else None
        ),
        "matriz_confusao": confusion_matrix(y_verdadeiro, previsoes, labels=[0, 1]).tolist(),
    }
