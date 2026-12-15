import unittest

import pandas as pd

from pycodes.model_validation import (
    avaliar_probabilidades,
    dividir_temporalmente,
    selecionar_limiar_f1,
)


class ModelValidationTests(unittest.TestCase):
    def test_divisao_temporal_mantem_ordem_e_percentuais_70_15_15(self):
        datas = pd.date_range("2026-01-01", periods=100, freq="D")
        dados = pd.DataFrame({"criado_em": datas[::-1], "valor": range(100)})

        divisao = dividir_temporalmente(dados)

        self.assertEqual([len(divisao[chave]) for chave in ("treino", "validacao", "teste")], [70, 15, 15])
        self.assertLessEqual(divisao["treino"]["criado_em"].max(), divisao["validacao"]["criado_em"].min())
        self.assertLessEqual(divisao["validacao"]["criado_em"].max(), divisao["teste"]["criado_em"].min())

    def test_limiar_usa_f1_e_desempata_com_maior_precisao(self):
        limiar, metricas = selecionar_limiar_f1([0, 0, 1, 1], [0.10, 0.40, 0.60, 0.90])

        self.assertEqual(limiar, 0.60)
        self.assertEqual(metricas["precisao"], 1.0)
        self.assertEqual(metricas["recall"], 1.0)
        self.assertEqual(metricas["f1"], 1.0)

    def test_split_rejeita_amostra_muito_pequena(self):
        dados = pd.DataFrame({"criado_em": pd.date_range("2026-01-01", periods=10, freq="D")})

        with self.assertRaises(ValueError):
            dividir_temporalmente(dados)

    def test_limiar_rejeita_validacao_com_uma_classe(self):
        with self.assertRaises(ValueError):
            selecionar_limiar_f1([0, 0, 0], [0.1, 0.3, 0.8])

    def test_metricas_incluem_f1_area_precision_recall_e_matriz(self):
        metricas = avaliar_probabilidades([0, 0, 1, 1], [0.1, 0.4, 0.6, 0.9], 0.6)

        self.assertEqual(metricas["precisao"], 1.0)
        self.assertEqual(metricas["recall"], 1.0)
        self.assertEqual(metricas["f1"], 1.0)
        self.assertEqual(metricas["matriz_confusao"], [[2, 0], [0, 2]])
        self.assertEqual(metricas["curva_precision"], [0.5, 2 / 3, 1.0, 1.0, 1.0])
        self.assertEqual(metricas["curva_recall"], [1.0, 1.0, 1.0, 0.5, 0.0])


if __name__ == "__main__":
    unittest.main()
