import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.analise.segmentos_semanticos import calcular_mapa, executar, preparar_segmentos
from src.modelagem.embeddings import GeradorEmbeddings


class GeradorFake:
    nome_modelo = 'fake'
    salvar = GeradorEmbeddings.salvar

    def gerar(self, textos):
        mapa = {'uva': [1., 0.], 'maçã': [.9, .1], 'moto': [0., 1.], 'carro': [.1, .9]}
        return np.array([mapa[t] for t in textos], dtype=np.float32)


class TestSegmentosSemanticos(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({'video_id': ['v'] * 4, 'segmento': [1, 2, 3, 4],
                                'texto': ['uva', 'maçã', 'moto', 'carro'],
                                'inicio_segundos': [0., 1., 2., 3.],
                                'sentimento': ['positivo', 'negativo', None, 'neutro'],
                                'score': [.2, -.2, None, 0.]})
        self.ids = ['v:1', 'v:2', 'v:3', 'v:4']
        self.vetores = GeradorFake().gerar(self.df.texto)

    def test_reordenacao_e_sentimento_nao_influenciam_fit(self):
        a, estado = calcular_mapa(self.df, self.ids, self.vetores)
        df = self.df.iloc[::-1].copy()
        df['sentimento'] = 'outro'
        ordem = [2, 0, 3, 1]
        b, _ = calcular_mapa(df, np.array(self.ids)[ordem], self.vetores[ordem])
        self.assertEqual(estado, 'ok')
        colunas = ['cluster_id', 'status_cluster', 'pca_1', 'pca_2']
        pd.testing.assert_frame_equal(a.set_index('segmento_id')[colunas].sort_index(),
                                      b.set_index('segmento_id')[colunas].sort_index())
        self.assertEqual(a.loc[0, 'cluster_id'], a.loc[1, 'cluster_id'])
        self.assertNotEqual(a.loc[0, 'cluster_id'], a.loc[2, 'cluster_id'])
        pd.testing.assert_series_equal(a['sentimento'], self.df['sentimento'])

    def test_duplicados_ids_invalidos_e_esquema(self):
        with self.assertRaisesRegex(ValueError, 'duplicado'):
            preparar_segmentos(pd.concat([self.df, self.df.iloc[[0]]]))
        for numero in ['', None, '0', '-1', '1.5']:
            with self.subTest(numero=numero), self.assertRaises(ValueError):
                preparar_segmentos(self.df.assign(segmento=[1, 2, 3, numero]))
        with self.assertRaises(ValueError):
            preparar_segmentos(self.df.assign(video_id=['v', '', 'v', 'v']))
        with self.assertRaises(ValueError):
            preparar_segmentos(self.df.drop(columns='texto'))
        with self.assertRaises(ValueError):
            calcular_mapa(self.df, ['v:1', 'v:1'], self.vetores[:2])

    def test_vazios_ausentes_e_vetores_invalidos(self):
        df = self.df.copy()
        df.loc[0, 'texto'] = '  '
        df.loc[1, 'texto'] = None
        ids = ['v:3']
        resultado, estado = calcular_mapa(df, ids, np.array([[np.nan, 1.]]))
        self.assertEqual(estado, 'vetores_insuficientes')
        self.assertEqual(resultado.status_cluster.tolist(), ['texto_vazio', 'texto_vazio', 'embedding_invalido', 'embedding_ausente'])
        self.assertTrue(resultado.cluster_id.isna().all())
        self.assertTrue(resultado[['pca_1', 'pca_2']].isna().all().all())
        df.loc[2, 'texto'] = 'moto'
        resultado, _ = calcular_mapa(df, ids, np.array([[0., 0.]]))
        self.assertEqual(resultado.loc[2, 'status_cluster'], 'embedding_invalido')

    def test_vazio_e_degenerado_tem_esquema_sem_inventar_grupos(self):
        vazio, estado = calcular_mapa(self.df.iloc[0:0], [], np.empty((0, 0)))
        self.assertEqual(estado, 'vetores_insuficientes')
        self.assertTrue({'segmento_id', 'cluster_id', 'status_cluster', 'pca_1', 'pca_2'}.issubset(vazio.columns))
        resultado, estado = calcular_mapa(self.df, self.ids, np.ones((4, 2)))
        self.assertEqual(estado, 'vetores_insuficientes')
        self.assertTrue(resultado.cluster_id.isna().all())
        self.assertTrue((resultado.status_cluster == 'vetores_insuficientes').all())

    def test_execucao_proveniencia_e_saida_vazia(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            entrada = pasta / 'entrada.csv'
            self.df.to_csv(entrada, index=False)
            saida = pasta / 'saida'
            dados, meta = executar(entrada, saida, GeradorFake())
            self.assertEqual(meta['origem_sha256'], hashlib.sha256(entrada.read_bytes()).hexdigest())
            self.assertEqual((saida / meta['origem_csv']).resolve(), entrada.resolve())
            self.assertEqual(json.loads((saida / 'entrada_semantica.json').read_text()), meta)
            with np.load(saida / meta['arquivo_embeddings'], allow_pickle=False) as npz:
                self.assertEqual(npz['ids'].tolist(), self.ids)
                self.assertEqual(str(npz['modelo']), 'fake')
            self.assertEqual(pd.read_csv(saida / meta['arquivo_clusters']).segmento_id.tolist(), self.ids)
            self.assertEqual(len(dados), 4)
            self.df.iloc[0:0].to_csv(entrada, index=False)
            dados, meta = executar(entrada, saida, GeradorFake())
            self.assertEqual(meta['status'], 'vetores_insuficientes')
            self.assertTrue(dados.empty)
            self.assertIn('pca_2', pd.read_csv(saida / meta['arquivo_clusters']).columns)


if __name__ == '__main__':
    unittest.main()
