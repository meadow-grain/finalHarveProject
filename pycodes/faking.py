# Requirements: pip install faker pandas numpy sqlalchemy psycopg[binary]

import os
import time
import random
import datetime
import numpy as np
import pandas as pd
from faker import Faker
from sqlalchemy import create_engine

# ==============================================================================
# CONFIGURAÇÃO DE CONEXÃO COM O BANCO DE DADOS
# ==============================================================================

# Efetue aqui a conexão com seu banco compatível com SQLAlchemy (PostgreSQL, MySQL, SQLite, etc.)

# ==============================================================================
# PARÂMETROS DE SIMULAÇÃO
# ==============================================================================
QTD_CARGA_INICIAL = 1500      # Volume inicial para popular o histórico (últimos 150 dias)
INJETAR_RUIDO_ETL = True      # Injeta ~4% de anomalias propositais para validar a auditoria do ETL
ATIVAR_MODO_LIVE = False      # Altere para True para inserir novos leads continuamente a cada 10s
INTERVALO_LIVE_SEGUNDOS = 10

fake = Faker("en_US")

# Principais estados americanos com pesos proporcionais à concentração logística
ESTADOS_EUA = [
    "TX", "CA", "FL", "IL", "GA", "OH", "PA", "NC", "TN", "IN",
    "MI", "MO", "NJ", "NY", "VA", "AZ", "WA", "WI", "MN", "AL",
    "SC", "KY", "LA", "OK", "CO", "OR", "IA", "KS", "AR", "MS",
    "NV", "UT", "NE", "NM", "ID", "WV", "NH", "ME", "MT", "DE",
    "SD", "ND", "AK", "VT", "WY", "HI", "RI", "CT", "MA", "MD"
]
PESOS_ESTADOS = [
    0.095, 0.085, 0.065, 0.055, 0.050, 0.045, 0.045, 0.040, 0.035, 0.035,
    0.030, 0.028, 0.026, 0.025, 0.024, 0.024, 0.022, 0.020, 0.018, 0.018,
    0.017, 0.016, 0.015, 0.015, 0.014, 0.013, 0.012, 0.011, 0.011, 0.010,
    0.010, 0.009, 0.008, 0.007, 0.006, 0.006, 0.005, 0.004, 0.004, 0.004,
    0.003, 0.003, 0.002, 0.002, 0.002, 0.002, 0.002, 0.003, 0.003, 0.004
]
PESOS_ESTADOS = np.array(PESOS_ESTADOS) / np.sum(PESOS_ESTADOS)

TRAILERS = ["Dry Van", "Reefer", "Flatbed"]
PESOS_TRAILERS = [0.50, 0.30, 0.20]

DORES = [
    "Mais dinheiro/milhas",
    "Mais folga",
    "Equipamento",
    "Comunicação",
    "Outros"
]
PESOS_DORES = [0.42, 0.22, 0.16, 0.12, 0.08]


def calcular_previsao_ganho(milhas: int, trailer: str, rota: str, folgas: int) -> float:
    """Replica a regra financeira da operação para manter consistência com o painel."""
    mult_t = 0.83 if trailer == "Dry Van" else (1.30 if trailer == "Flatbed" else 1.10)
    mult_r = 1.20 if rota == "OTR" else (0.90 if rota == "Regional" else 0.65)
    valor = (milhas * mult_t * mult_r) * (1 - (folgas * 0.05))
    return round(max(valor, 250.0), 2)


def gerar_lote_leads(quantidade: int, dias_retroativos: int = 150) -> pd.DataFrame:
    """Gera um DataFrame de leads com correlações realistas entre perfil, expectativa e qualificação."""
    agora = datetime.datetime.now()
    registros = []

    for _ in range(quantidade):
        nome = fake.name()
        estado = str(np.random.choice(ESTADOS_EUA, p=PESOS_ESTADOS))

        # Distribuição de experiência CDL (com ~8% fora da janela 1-30 anos para alimentar o funil)
        if random.random() < 0.08:
            anos_cdl = random.choice([0, 31, 33, 35, 38])
        else:
            anos_cdl = int(np.clip(np.random.gamma(shape=2.6, scale=4.2), 1, 30))

        # Motoristas mais experientes tendem a migrar gradualmente de OTR para Regional/Local
        if anos_cdl <= 5:
            pesos_rota = [0.55, 0.30, 0.15]
        elif anos_cdl <= 15:
            pesos_rota = [0.38, 0.40, 0.22]
        else:
            pesos_rota = [0.22, 0.46, 0.32]
        rota = str(np.random.choice(["OTR", "Regional", "Local"], p=pesos_rota))

        trailer = str(np.random.choice(TRAILERS, p=PESOS_TRAILERS))
        dor_cliente = str(np.random.choice(DORES, p=PESOS_DORES))
        empregado = 1 if random.random() < 0.64 else 0

        # Milhagem e folgas coerentes com o tipo de rota escolhida
        if rota == "OTR":
            milhas = int(np.clip(np.random.normal(2650, 320), 1600, 3500))
            folgas = int(np.clip(np.random.normal(4, 1.3), 1, 8))
        elif rota == "Regional":
            milhas = int(np.clip(np.random.normal(1950, 260), 1100, 2800))
            folgas = int(np.clip(np.random.normal(6, 1.5), 2, 10))
        else:
            milhas = int(np.clip(np.random.normal(1250, 220), 500, 2000))
            folgas = int(np.clip(np.random.normal(8, 1.6), 4, 14))

        previsao_ganho = calcular_previsao_ganho(milhas, trailer, rota, folgas)

        # Expectativa salarial influenciada pela previsão da rota, experiência e situação de emprego
        fator_ambicao = np.random.normal(1.03, 0.18)
        bonus_exp = anos_cdl * 14.0
        bonus_emp = 140.0 if empregado == 1 else -90.0
        expectativa_ganho = round(
            float(np.clip((previsao_ganho * fator_ambicao) + bonus_exp + bonus_emp, 650.0, 5800.0)),
            2
        )

        # Regra probabilística de qualificação (permite que os modelos de ML encontrem padrões reais)
        if anos_cdl < 1 or anos_cdl > 30:
            qualificou = 0
        else:
            score = 0.15
            razao_fin = expectativa_ganho / max(previsao_ganho, 1.0)

            if razao_fin <= 0.95:
                score += 0.48
            elif razao_fin <= 1.05:
                score += 0.30
            elif razao_fin <= 1.15:
                score += 0.08
            else:
                score -= 0.25

            if empregado == 1:
                score += 0.10
            if 2 <= anos_cdl <= 25:
                score += 0.08
            if trailer in ("Flatbed", "Reefer"):
                score += 0.05

            prob_final = float(np.clip(score, 0.03, 0.94))
            qualificou = 1 if random.random() < prob_final else 0

        # Distribui a data de criação ao longo da janela definida (com leve crescimento recente)
        if dias_retroativos > 0:
            peso_tempo = random.random() ** 0.85
            delta_segundos = int(peso_tempo * dias_retroativos * 86400)
            criado_em = agora - datetime.timedelta(seconds=delta_segundos)
        else:
            criado_em = agora

        # Injeta ruídos controlados (~4%) para exercitar o pipeline ETL do dashboard
        if INJETAR_RUIDO_ETL and random.random() < 0.04:
            tipo_ruido = random.choice(["texto", "numero", "outlier"])
            if tipo_ruido == "texto":
                nome = f"  {nome.lower()}  "
                estado = f" {estado.lower()} "
                trailer = trailer.lower()
                dor_cliente = random.choice(["N/A", "", "null"])
            elif tipo_ruido == "numero":
                anos_cdl = -abs(anos_cdl) if anos_cdl > 0 else -2
                milhas = 0
            elif tipo_ruido == "outlier":
                expectativa_ganho = round(random.choice([-150.0, 0.0, 89000.0]), 2)

        registros.append({
            "nome": nome,
            "estado": estado,
            "anos_cdl": anos_cdl,
            "trailer": trailer,
            "rota": rota,
            "dor_cliente": dor_cliente,
            "milhas": milhas,
            "folgas": folgas,
            "empregado": empregado,
            "expectativa_ganho": expectativa_ganho,
            "previsao_ganho": previsao_ganho,
            "qualificou": qualificou,
            "criado_em": criado_em.replace(microsecond=0)
        })

    df_lote = pd.DataFrame(registros)

    # Adiciona alguns reenvios duplicados (~1%) para testar a deduplicação do ETL
    if INJETAR_RUIDO_ETL and len(df_lote) >= 20:
        duplicados = df_lote.sample(n=max(1, int(len(df_lote) * 0.01)), random_state=42)
        df_lote = pd.concat([df_lote, duplicados], ignore_index=True)

    return df_lote


def inserir_no_banco(df: pd.DataFrame) -> None:
    df.to_sql("leads", con=engine, if_exists="append", index=False, method="multi", chunksize=500)


if __name__ == "__main__":
    print(f"Gerando carga inicial de {QTD_CARGA_INICIAL} leads sintéticos...")
    df_inicial = gerar_lote_leads(QTD_CARGA_INICIAL, dias_retroativos=150)
    inserir_no_banco(df_inicial)
    print(f"Sucesso! {len(df_inicial)} registros inseridos na tabela 'leads'.")

    if ATIVAR_MODO_LIVE:
        print(f"Modo Live ativado. Inserindo novos leads a cada {INTERVALO_LIVE_SEGUNDOS}s (Ctrl+C para parar)...")
        try:
            while True:
                time.sleep(INTERVALO_LIVE_SEGUNDOS)
                qtd_novos = random.randint(1, 3)
                df_live = gerar_lote_leads(qtd_novos, dias_retroativos=0)
                inserir_no_banco(df_live)
                print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] +{len(df_live)} lead(s) inserido(s).")
        except KeyboardInterrupt:
            print("\nExecução encerrada pelo usuário.")