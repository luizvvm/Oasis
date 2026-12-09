import unittest

import pandas as pd

from planejamento import calcular_pesos, planejar_unidades
from planejamento import distancias_ate_rede


class PlanejamentoTests(unittest.TestCase):
    def setUp(self):
        self.acidentes = pd.DataFrame(
            {
                "latitude": [-22.0, -22.0, -22.0],
                "longitude": [-43.0, -42.9, -42.8],
                "mortos": [0, 1, 0],
                "feridos_graves": [0, 0, 1],
                "feridos_leves": [0, 0, 0],
                "condicao_metereologica": ["Céu Claro", "Chuva", "Nublado"],
                "fase_dia": ["Pleno dia", "Plena Noite", "Pleno dia"],
            }
        )
        self.unidades = pd.DataFrame(
            {"latitude": [-22.0], "longitude": [-43.0]}
        )

    def test_sugestoes_reduzem_a_distancia_ponderada(self):
        resultado = planejar_unidades(self.acidentes, self.unidades, quantidade=2)
        self.assertEqual(len(resultado.sugestoes), 2)
        self.assertLess(
            (resultado.distancias_depois_km * resultado.pesos).sum(),
            (resultado.distancias_antes_km * resultado.pesos).sum(),
        )

    def test_clima_e_gravidade_alteram_os_pesos(self):
        pesos = calcular_pesos(self.acidentes)
        self.assertGreater(pesos[1], pesos[0])
        self.assertGreater(pesos[2], pesos[0])

    def test_distancias_sao_calculadas_em_graus_geograficos(self):
        _, distancias = distancias_ate_rede(self.acidentes, self.unidades)
        self.assertAlmostEqual(distancias[1], 10.36, delta=0.1)
        self.assertGreater(distancias[2], 20)

    def test_rejeita_rede_sem_unidades(self):
        with self.assertRaisesRegex(ValueError, "unidades de saúde"):
            planejar_unidades(
                self.acidentes,
                self.unidades.iloc[0:0],
                quantidade=1,
            )


if __name__ == "__main__":
    unittest.main()
