import unittest
import importlib.util
from pathlib import Path
import sys

from pycodes.business_rules import (
    calcular_mes_evolucao,
    calcular_previsao_ganho,
    calcular_probabilidade_qualificacao,
    qualificar_lead,
)


class BusinessRulesTests(unittest.TestCase):
    def test_placeholder_generator_uses_shared_forecast_rule(self):
        script = Path(__file__).resolve().parents[1] / "pycodes" / "faking-placeholder.py"
        spec = importlib.util.spec_from_file_location("faking_placeholder", script)
        placeholder = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(script.parent))
        try:
            spec.loader.exec_module(placeholder)
        finally:
            sys.path.remove(str(script.parent))

        previous_noise_setting = placeholder.INJETAR_RUIDO_ETL
        placeholder.INJETAR_RUIDO_ETL = False
        try:
            leads = placeholder.gerar_lote_leads(10, dias_retroativos=0)
        finally:
            placeholder.INJETAR_RUIDO_ETL = previous_noise_setting

        for lead in leads.itertuples(index=False):
            self.assertEqual(
                lead.previsao_ganho,
                calcular_previsao_ganho(lead.milhas, lead.trailer, lead.rota, lead.folgas),
            )

    def test_previsao_uses_shared_route_trailer_time_and_multiplier_rules(self):
        self.assertEqual(calcular_previsao_ganho(1000, "Dry Van", "OTR", 4), 956.16)

    def test_probability_matches_financial_ratio_and_timeline_adjustment(self):
        probability = calcular_probabilidade_qualificacao(
            anos_cdl=5,
            estado="NY",
            empregado=1,
            expectativa_ganho=1000,
            previsao_ganho=1000,
            mes_evolucao=6,
        )
        self.assertEqual(probability, 0.5)

    def test_financial_ratio_at_or_below_half_stays_unqualified(self):
        probability = calcular_probabilidade_qualificacao(
            anos_cdl=5,
            estado="NY",
            empregado=0,
            expectativa_ganho=1000,
            previsao_ganho=500,
            mes_evolucao=12,
        )
        self.assertEqual(probability, 0.0)

    def test_probability_applies_unemployment_and_regional_adjustments(self):
        probability = calcular_probabilidade_qualificacao(
            anos_cdl=5,
            estado="IL",
            empregado=0,
            expectativa_ganho=1000,
            previsao_ganho=1000,
            mes_evolucao=12,
        )
        self.assertEqual(probability, 1.0)

    def test_ineligible_experience_and_states_have_zero_probability(self):
        for years, state in ((0, "TX"), (31, "TX"), (5, "AK"), (5, "HI")):
            with self.subTest(years=years, state=state):
                self.assertEqual(
                    calcular_probabilidade_qualificacao(
                        anos_cdl=years,
                        estado=state,
                        empregado=1,
                        expectativa_ganho=1000,
                        previsao_ganho=1500,
                        mes_evolucao=12,
                    ),
                    0.0,
                )

    def test_qualification_uses_probability_threshold(self):
        inputs = dict(
            anos_cdl=5,
            estado="NY",
            empregado=1,
            expectativa_ganho=1000,
            previsao_ganho=1000,
            mes_evolucao=6,
        )
        self.assertTrue(qualificar_lead(**inputs, sorteio=0.49))
        self.assertFalse(qualificar_lead(**inputs, sorteio=0.5))

    def test_month_evolution_matches_twelve_month_simulation_window(self):
        self.assertEqual(calcular_mes_evolucao(360), 0.0)
        self.assertEqual(calcular_mes_evolucao(180), 6.0)
        self.assertEqual(calcular_mes_evolucao(0), 12.0)


if __name__ == "__main__":
    unittest.main()
