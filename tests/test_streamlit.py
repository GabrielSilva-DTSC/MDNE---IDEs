"""Testes de interface com arquivos temporários, sem tocar dados do projeto."""
import json
import base64
import hashlib
from dataclasses import replace
from unittest.mock import patch
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.local_script_runner import LocalScriptRunner

ROOT = Path(__file__).resolve().parents[1]


class InterfaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for nome in ('main.py', 'app.py', 'app_etapa2.py', 'app_etapa3.py'):
            shutil.copy(ROOT / nome, self.root / nome)
        self.proc = self.root / 'dados' / 'processados'
        self.proc.mkdir(parents=True)
        self.e3 = self.proc / 'etapa3'
        self.e3.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def app(self, nome):
        at = AppTest.from_file(str(self.root / nome), default_timeout=30).run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        return at

    def test_navegacao_sem_dados(self):
        at = self.app('main.py')
        for pagina in ('app_etapa2.py', 'app_etapa3.py', 'app.py'):
            at.switch_page(pagina).run()
            self.assertFalse(at.exception, [e.message for e in at.exception])
            self.assertTrue(at.info or at.error or at.warning)

    def test_clusters_ids_e_filtro_vazio(self):
        df = pd.DataFrame([{'comentario_id':'a','texto':'primeiro','sentimento':None}, {'comentario_id':'b','texto':'segundo','sentimento':'positivo'}])
        df.to_csv(self.proc / 'comentarios_etapa2.csv', index=False)
        pd.DataFrame([{'comentario_id':'b','cluster_id':2,'status_cluster':'agrupado'}, {'comentario_id':'a','cluster_id':None,'status_cluster':'embedding_ausente'}]).to_csv(self.proc / 'comentarios_cluster.csv', index=False)
        pd.DataFrame([{'comentario_id':'b','distancia_centroide':0.1}]).to_csv(self.proc / 'comentarios_cluster_exemplos.csv', index=False)
        np.savez(self.proc / 'comentarios_etapa2_embeddings.npz', ids=np.array(['b','a']), embeddings=np.array([[1.,0.],[0.,1.]]))
        at = self.app('app_etapa2.py')
        metric = next(m for m in at.metric if m.label == 'Sem cluster / vetor')
        self.assertEqual(metric.value, '1')
        self.assertTrue(any('embedding_ausente' in str(d.value) for d in at.dataframe))
        at.multiselect[0].set_value([]).run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertTrue(any('Nenhum cluster' in x.value for x in at.info))

    def test_mapa_clusters_ids_cores_e_pca_estavel(self):
        comentarios = [
            {"comentario_id": "a", "texto": "alfa", "sentimento": "positivo", "nome_video": "video A"},
            {"comentario_id": "b", "texto": "beta", "sentimento": "negativo", "nome_video": "video B"},
            {"comentario_id": "c", "texto": "gama", "sentimento": "positivo", "nome_video": "video C"},
            {"comentario_id": "d", "texto": "invalido", "sentimento": "positivo", "nome_video": "video D"},
        ]
        pd.DataFrame(comentarios).to_csv(self.proc / "comentarios_etapa2.csv", index=False)
        pd.DataFrame([
            {"comentario_id": "c", "cluster_id": 2, "status_cluster": "agrupado"},
            {"comentario_id": "a", "cluster_id": 1, "status_cluster": "agrupado"},
            {"comentario_id": "d", "cluster_id": 2, "status_cluster": "agrupado"},
            {"comentario_id": "b", "cluster_id": 2, "status_cluster": "agrupado"},
        ]).to_csv(self.proc / "comentarios_cluster.csv", index=False)
        np.savez(self.proc / "comentarios_etapa2_embeddings.npz", ids=np.array(["d", "c", "a", "b"]),
                 embeddings=np.array([[np.nan, 1], [0, 2], [1, 0], [1, 1]]))
        at = self.app("app_etapa2.py")

        def chart(test):
            for element in test.get("plotly_chart"):
                fig = json.loads(element.proto.spec)
                if fig.get("layout", {}).get("title", {}).get("text") == "Projeção PCA por cluster":
                    return fig
            self.fail("Mapa de clusters não encontrado")

        def valores(v):
            return np.frombuffer(base64.b64decode(v["bdata"]), dtype=np.dtype(v["dtype"])).tolist() if isinstance(v, dict) else v

        def pontos(fig):
            resultado = {}
            for trace in fig["data"]:
                for x, y, dados in zip(valores(trace["x"]), valores(trace["y"]), trace["customdata"]):
                    resultado[dados[0]] = (trace["name"], trace["marker"]["color"], x, y, dados)
            return resultado

        antes = pontos(chart(at))
        self.assertEqual(set(antes), {"a", "b", "c"})
        self.assertEqual({i: v[0] for i, v in antes.items()}, {"a": "1", "b": "2", "c": "2"})
        self.assertEqual(antes["a"][4][1:4], ["alfa", "positivo", "video A"])
        self.assertEqual(antes["b"][1], antes["c"][1])
        self.assertNotEqual(antes["a"][1], antes["b"][1])
        self.assertTrue(any("3 de 3" in x.value for x in at.caption))
        self.assertTrue(any("inválido" in x.value for x in at.warning))
        at.multiselect[0].set_value(["positivo"]).run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        depois = pontos(chart(at))
        self.assertEqual(set(depois), {"a", "c"})
        for ident in depois:
            self.assertEqual(depois[ident][:4], antes[ident][:4])
        next(x for x in at.text_input if x.label == "Buscar texto ou IDE").set_value("sem correspondência").run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertTrue(any("Nenhum ponto com cluster" in x.value for x in at.info))

    def test_mapa_clusters_respeita_limite(self):
        ids = [f"id{i:03}" for i in range(205)]
        pd.DataFrame({"comentario_id": ids, "texto": ids, "sentimento": "positivo"}).to_csv(self.proc / "comentarios_etapa2.csv", index=False)
        pd.DataFrame({"comentario_id": ids[::-1], "cluster_id": [0] * len(ids), "status_cluster": "agrupado"}).to_csv(self.proc / "comentarios_cluster.csv", index=False)
        np.savez(self.proc / "comentarios_etapa2_embeddings.npz", ids=np.array(ids), embeddings=np.column_stack((np.arange(1, 206), np.ones(205))))
        at = self.app("app_etapa2.py")
        at.slider[0].set_value(200).run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertTrue(any("200 de 205 pontos elegíveis" in c.value for c in at.caption))

    def test_mapa_clusters_sem_embeddings_e_invalidos(self):
        pd.DataFrame([{"comentario_id": "a", "texto": "a", "sentimento": "positivo"},
                      {"comentario_id": "b", "texto": "b", "sentimento": "positivo"}]).to_csv(self.proc / "comentarios_etapa2.csv", index=False)
        pd.DataFrame([{"comentario_id": "a", "cluster_id": 0, "status_cluster": "agrupado"},
                      {"comentario_id": "b", "cluster_id": 0, "status_cluster": "agrupado"}]).to_csv(self.proc / "comentarios_cluster.csv", index=False)
        at = self.app("app_etapa2.py")
        self.assertTrue(any("ao menos dois embeddings válidos" in x.value for x in at.info))
        np.savez(self.proc / "comentarios_etapa2_embeddings.npz", ids=np.array(["a", "b"]), embeddings=np.array([[0, 0], [np.inf, 1]]))
        at = self.app("app_etapa2.py")
        self.assertTrue(any("ao menos dois embeddings válidos" in x.value for x in at.info))
        self.assertTrue(any("2 embedding(s) inválido(s)" in x.value for x in at.warning))

    def test_e3_visual_sem_fala_e_arquivos_parciais(self):
        manifesto = {'nome_video':'Vídeo', 'transcricao':{'modelo':'base','device':'cpu'}, 'arquivo_segmentos':'v_segmentos.csv', 'visual':{'estado':'analisado','arquivo_quadros':'v_quadros.csv','metodo':'amostra','limitacoes':'sem OCR'}}
        (self.e3 / 'v_manifesto.json').write_text(json.dumps(manifesto))
        pd.DataFrame(columns=['inicio_segundos','fim_segundos','texto','sentimento']).to_csv(self.e3 / 'v_segmentos.csv',index=False)
        pd.DataFrame([{'arquivo':'ausente.png','timestamp_segundos':5,'largura':640,'altura':360,'media_r':1,'media_g':2,'media_b':3,'brilho_medio':2,'sha256':'abc'}]).to_csv(self.e3 / 'v_quadros.csv',index=False)
        (self.e3 / 'a_segmentos.csv').write_text('inicio_segundos,fim_segundos,texto,sentimento\n0,1,legado,neutro\n')
        at = self.app('app_etapa3.py')
        self.assertEqual(at.selectbox[0].value, 'v')
        self.assertTrue(any('Tempo solicitado: 5' in x.value for x in at.markdown))
        self.assertTrue(any('Imagem do quadro ausente' in x.value for x in at.warning))
        (self.e3 / 'v_quadros.csv').write_text('invalido\n1\n')
        at = self.app('app_etapa3.py')
        self.assertTrue(any('colunas necessárias ausentes' in x.value for x in at.warning))

    def test_e3_filtro_e_legado(self):
        pd.DataFrame([{'inicio_segundos':0,'fim_segundos':1,'texto':'teste','sentimento':'neutro'}]).to_csv(self.e3 / 'v_segmentos.csv',index=False)
        at = self.app('app_etapa3.py')
        self.assertTrue(any('legado não validado' in x.value for x in at.warning))
        at.multiselect[0].set_value([]).run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertTrue(any('Nenhum segmento corresponde' in x.value for x in at.info))

    def criar_mapa_e3(self):
        fonte = pd.DataFrame([
            {'video_id': 'v', 'segmento': 1, 'inicio_segundos': 0, 'fim_segundos': 2, 'texto': 'alfa', 'sentimento': 'positivo', 'score': 0.5},
            {'video_id': 'v', 'segmento': 2, 'inicio_segundos': 2, 'fim_segundos': 5, 'texto': 'beta', 'sentimento': 'negativo', 'score': -0.5},
            {'video_id': 'v', 'segmento': 3, 'inicio_segundos': 5, 'fim_segundos': 9, 'texto': 'gama', 'sentimento': 'positivo', 'score': 0.1},
        ])
        caminho = self.e3 / 'v_segmentos.csv'
        fonte.to_csv(caminho, index=False)
        mapa = fonte.iloc[[2, 0, 1]].copy()
        mapa['segmento_id'] = ['v:3', 'v:1', 'v:2']
        mapa['cluster_id'] = [1, 0, 1]
        mapa['status_cluster'] = 'agrupado'
        mapa['pca_1'] = [3.0, 1.0, 2.0]
        mapa['pca_2'] = [-3.0, -1.0, -2.0]
        mapa.to_csv(self.e3 / 'v_segmentos_clusters.csv', index=False)
        meta = {'origem_csv': caminho.name, 'origem_sha256': hashlib.sha256(caminho.read_bytes()).hexdigest(),
                'arquivo_clusters': 'v_segmentos_clusters.csv', 'modelo_embedding': 'modelo-teste', 'seed': 42,
                'clusters': 2, 'quantidade_segmentos': 3, 'status': 'ok', 'limitacoes': 'exploratório'}
        (self.e3 / 'v_segmentos_semantica.json').write_text(json.dumps(meta), encoding='utf-8')
        # Um manifesto atual de outra versão não deve superar o mapa válido.
        (self.e3 / 'a_manifesto.json').write_text(json.dumps({'transcricao': {'modelo': 'base'}, 'visual': {}, 'arquivo_segmentos': 'a_segmentos.csv'}))
        pd.DataFrame([{'inicio_segundos': 0, 'fim_segundos': 20, 'texto': 'amostra', 'sentimento': 'neutro'}]).to_csv(self.e3 / 'a_segmentos.csv', index=False)
        return caminho, mapa, meta

    def test_e3_mapa_ids_filtros_cores_e_prioridade(self):
        self.criar_mapa_e3()
        at = self.app('app_etapa3.py')
        self.assertEqual(next(s for s in at.selectbox if s.label == 'Arquivo processado').value, 'v')
        self.assertTrue(any('modelo de transcrição e método de sentimento não registrados' in x.value for x in at.warning))

        def pontos():
            fig = next(json.loads(e.proto.spec) for e in at.get('plotly_chart')
                       if json.loads(e.proto.spec).get('layout', {}).get('title', {}).get('text') == 'Projeção PCA dos segmentos por cluster')
            saida = {}
            for trace in fig['data']:
                def valores(v):
                    return np.frombuffer(base64.b64decode(v['bdata']), dtype=np.dtype(v['dtype'])).tolist() if isinstance(v, dict) else v
                for x, y, dados in zip(valores(trace['x']), valores(trace['y']), trace['customdata']):
                    saida[dados[0]] = (trace['name'], trace['marker']['color'], x, y, dados)
            return saida

        antes = pontos()
        self.assertEqual(set(antes), {'v:1', 'v:2', 'v:3'})
        self.assertEqual(antes['v:1'][0:4], ('0', '#FF8B5B', 1.0, -1.0))
        self.assertEqual(antes['v:2'][0:4], ('1', '#77C9B3', 2.0, -2.0))
        self.assertEqual(antes['v:1'][4][1:], [0, 2, 'alfa', 'positivo'])
        self.assertTrue(any('3 de 3 segmentos agrupados' in c.value for c in at.caption))
        next(w for w in at.multiselect if w.label == 'Sentimentos').set_value(['positivo']).run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        depois = pontos()
        self.assertEqual(set(depois), {'v:1', 'v:3'})
        for ident in depois:
            self.assertEqual(depois[ident], antes[ident])
        next(w for w in at.multiselect if w.label == 'Clusters dos segmentos').set_value(['1']).run()
        self.assertEqual(set(pontos()), {'v:3'})
        self.assertEqual(pontos()['v:3'], antes['v:3'])
        next(w for w in at.multiselect if w.label == 'Clusters dos segmentos').set_value([]).run()
        self.assertTrue(any('Nenhum segmento agrupado' in x.value for x in at.info))
        next(w for w in at.selectbox if w.label == 'Arquivo processado').select('a').run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertTrue(any('apenas para a versão completa' in x.value for x in at.info))
        self.assertFalse(any(json.loads(e.proto.spec).get('layout', {}).get('title', {}).get('text') == 'Projeção PCA dos segmentos por cluster' for e in at.get('plotly_chart')))

    def test_e3_mapa_rejeita_fonte_e_artefatos_invalidos(self):
        origem, mapa, meta = self.criar_mapa_e3()
        cluster = self.e3 / 'v_segmentos_clusters.csv'
        manifesto = self.e3 / 'v_segmentos_semantica.json'

        def verificar(motivo):
            at = self.app('app_etapa3.py')
            next(w for w in at.selectbox if w.label == 'Arquivo processado').select('v').run()
            self.assertFalse(at.exception, [e.message for e in at.exception])
            self.assertTrue(any(motivo in x.value for x in at.info), [x.value for x in at.info])
            self.assertFalse(any(json.loads(e.proto.spec).get('layout', {}).get('title', {}).get('text') == 'Projeção PCA dos segmentos por cluster' for e in at.get('plotly_chart')))
            self.assertTrue(any(d.value.shape[0] == 3 for d in at.dataframe))

        original = origem.read_bytes()
        origem.write_bytes(original + b'\n')
        verificar('hash da origem alterado')
        origem.write_bytes(original)
        for campo, valor, motivo in [('origem_csv', '../fora.csv', 'origem do mapa'), ('arquivo_clusters', '../fora.csv', 'caminho do arquivo'), ('status', 'erro', 'processamento incompleto')]:
            with self.subTest(campo=campo):
                manifesto.write_text(json.dumps({**meta, campo: valor}))
                verificar(motivo)
        manifesto.unlink()
        verificar('artefatos do mapa ausentes')
        manifesto.write_text(json.dumps(meta))
        for tipo in ('duplicado', 'ausente', 'coordenada', 'cluster'):
            with self.subTest(tipo=tipo):
                invalido = mapa.copy()
                if tipo == 'duplicado':
                    invalido.loc[invalido.index[0], 'segmento_id'] = 'v:1'
                elif tipo == 'ausente':
                    invalido.loc[invalido.index[0], 'segmento_id'] = 'v:99'
                elif tipo == 'coordenada':
                    invalido.loc[invalido.index[0], 'pca_1'] = float('inf')
                else:
                    invalido.loc[invalido.index[0], 'cluster_id'] = 8
                invalido.to_csv(cluster, index=False)
                verificar({'duplicado': 'duplicados', 'ausente': 'não correspondem', 'coordenada': 'coordenadas', 'cluster': 'cluster inválidos'}[tipo])
        cluster.unlink()
        verificar('artefatos do mapa ausentes')

    def test_e3_mapa_fonte_ausente_nao_quebra_pagina(self):
        origem, _, _ = self.criar_mapa_e3()
        (self.e3 / 'v_manifesto.json').write_text('{}')
        origem.unlink()
        at = self.app('app_etapa3.py')
        next(w for w in at.selectbox if w.label == 'Arquivo processado').select('v').run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertTrue(any('origem do mapa' in x.value for x in at.info))
        self.assertTrue(any('Nenhum segmento disponível' in x.value for x in at.info))


class NavegacaoRealTest(unittest.TestCase):
    def verificar(self, at):
        self.assertFalse(at.exception, [e.message for e in at.exception])
        self.assertFalse([m for m in at._last_run_msgs if m.HasField("page_not_found")])

    def test_navegacao_real_tres_paginas(self):
        self.assertFalse((ROOT / "pages").exists(), "Diretório pages ativa a navegação legada")
        at = AppTest.from_file(str(ROOT / "main.py"), default_timeout=30).run()
        self.verificar(at)
        for pagina in ("app_etapa2.py", "app_etapa3.py", "app.py"):
            at.switch_page(pagina).run()
            self.verificar(at)

    def test_entrada_direta_por_url(self):
        original = LocalScriptRunner.request_rerun
        for nome, marcador in (("Etapa_2", "Além do"), ("Etapa_3", "Etapa 3 — áudio e vídeo")):
            with self.subTest(url=nome):
                def request(runner, data):
                    return original(runner, replace(data, page_name=nome, page_script_hash=""))
                with patch.object(LocalScriptRunner, "request_rerun", request):
                    at = AppTest.from_file(str(ROOT / "main.py"), default_timeout=30).run()
                self.verificar(at)
                self.assertTrue(any(marcador in elemento.value for elemento in list(at.markdown) + list(at.title)), f"Página {nome} não abriu")


if __name__ == '__main__':
    unittest.main()
