import unittest

import numpy as np
import pandas as pd

from src.modelagem.clusterizacao import clusterizar


class TestClusterizacao(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({"comentario_id": ["a", "b", "c", "d", "e"],
                                "sentimento": ["positivo", "negativo", "neutro", None, None],
                                "p_pos": [.8, .1, .1, None, None],
                                "p_neu": [.1, .1, .8, None, None],
                                "p_neg": [.1, .8, .1, None, None],
                                "score": [.7, -.7, 0., None, None],
                                "metodo_sentimento": ["modelo", "modelo", "modelo", None, None]})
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

    def test_colunas_de_sentimento_ausentes_sao_identificadas(self):
        campos = ["sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"]
        for campo in campos:
            with self.subTest(campo=campo), self.assertRaisesRegex(ValueError, campo):
                self.executar(df=self.df.drop(columns=[campo]))
        with self.assertRaises(ValueError) as erro:
            self.executar(df=self.df[["comentario_id"]])
        for campo in campos:
            self.assertIn(campo, str(erro.exception))

    def test_sentimento_preservado_por_id_inclusive_nao_classificados(self):
        campos = ["sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"]
        entrada = self.df.iloc[::-1]
        resultado, _ = self.executar(df=entrada, ids=self.ids[::-1], vetores=self.vetores[::-1])
        pd.testing.assert_frame_equal(entrada.set_index("comentario_id")[campos].sort_index(),
                                      resultado.set_index("comentario_id")[campos].sort_index(),
                                      check_index_type=False)
        linha = resultado.set_index("comentario_id").loc["d"]
        self.assertEqual(linha["status_cluster"], "agrupado")
        self.assertTrue(pd.notna(linha["cluster_id"]))
        self.assertTrue(linha[campos].isna().all())


if __name__ == "__main__":
    unittest.main()
