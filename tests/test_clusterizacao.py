import unittest

import numpy as np
import pandas as pd

from src.modelagem.clusterizacao import clusterizar


class TestClusterizacao(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({"comentario_id": ["a", "b", "c", "d", "e"],
                                "sentimento": ["positivo", "negativo", "neutro", "positivo", None]})
        self.ids = np.array(["a", "b", "c", "d"])
        self.vetores = np.array([[1., 0.], [.99, .01], [0., 1.], [.01, .99]])

    def executar(self, df=None, ids=None, vetores=None):
        return clusterizar(self.df if df is None else df, self.ids if ids is None else ids,
                           self.vetores if vetores is None else vetores, n_clusters=2)

    def test_ids_reordenados_e_sentimento_nao_alteram_resultado(self):
        original, exemplos = self.executar()
        ordem = [2, 0, 3, 1]
        df = self.df.iloc[::-1].copy()
        df["sentimento"] = "outro"
        outro, _ = self.executar(df, self.ids[ordem], self.vetores[ordem])
        pd.testing.assert_series_equal(original.set_index("comentario_id").cluster_id.sort_index(),
                                       outro.set_index("comentario_id").cluster_id.sort_index())
        ids = original.set_index("comentario_id")
        self.assertEqual(ids.loc["a", "cluster_id"], ids.loc["b", "cluster_id"])
        self.assertNotEqual(ids.loc["a", "cluster_id"], ids.loc["c", "cluster_id"])
        self.assertEqual(ids.loc["e", "status_cluster"], "embedding_ausente")
        self.assertTrue(pd.isna(ids.loc["e", "cluster_id"]))
        self.assertEqual(len(exemplos), 4)

    def test_duplicatas_e_ids_vazios_rejeitados_nas_duas_fontes(self):
        for ids in (["a", "a", "c", "d"], ["a", "", "c", "d"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.executar(ids=ids)
        for ids in (["a", "a", "c", "d", "e"], ["a", None, "c", "d", "e"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.executar(df=self.df.assign(comentario_id=ids))

    def test_vetores_invalidos_nao_recebem_cluster(self):
        vetores = np.array([[1., 0.], [0., 0.], [np.nan, 1.], [0., 1.]])
        resultado, _ = self.executar(vetores=vetores)
        por_id = resultado.set_index("comentario_id")
        for identificador in ["b", "c"]:
            self.assertEqual(por_id.loc[identificador, "status_cluster"], "embedding_invalido")
            self.assertTrue(pd.isna(por_id.loc[identificador, "cluster_id"]))

    def test_dimensoes_e_quantidade_insuficiente_sao_rejeitadas(self):
        with self.assertRaises(ValueError):
            self.executar(vetores=self.vetores[:3])
        with self.assertRaises(ValueError):
            self.executar(vetores=np.ones((4, 2)))


if __name__ == "__main__":
    unittest.main()
