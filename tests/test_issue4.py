"""Regressões da issue 4, offline e com saídas temporárias."""
import json
import shutil
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import etapa1
from src import comum
from src.analise import graficos, ides as analise_ides

ROOT = Path(__file__).resolve().parents[1]


def fake_nlp(df, col_leve, col_pesada):
    df = df.copy()
    df['lemas'] = df[col_pesada].fillna('')
    df['entidades'] = ''
    return df


def escrever_execucao(pasta, texto, *, encerramento='api_esgotada', limite=0):
    pasta.mkdir(parents=True, exist_ok=True)
    video = 'abcdefghijk'
    registro = {'video_id': video, 'comentario_id': 'c1', 'tipo': 'principal',
                'texto': texto, 'curtidas': 1}
    (pasta / 'manifesto.json').write_text(json.dumps({'iniciada_em': '2026-10-12T22:45:59+00:00',
                                                     'resultados': [{'video_id': video, 'status': 'concluido'}]}))
    (pasta / f'{video}.json').write_text(json.dumps({'video': {'id': video, 'titulo': 'Vídeo'},
        'coleta': {'ordem': 'time', 'limite': limite, 'encerramento': encerramento, 'status': 'concluido'},
        'comentarios': [registro]}))


def abrir_app(raiz):
    shutil.copy(ROOT / 'app.py', raiz / 'app.py')
    app = AppTest.from_file(str(raiz / 'app.py'), default_timeout=30).run()
    assert not app.exception, [e.message for e in app.exception]
    return app


def test_reexecucao_e_painel(tmp_path, monkeypatch):
    proc, inter = tmp_path / 'dados/processados', tmp_path / 'dados/intermediarios'
    assets, tabelas = tmp_path / 'relatorio/assets', tmp_path / 'relatorio/tabelas'
    for atributo, caminho in [('PROCESSADOS', proc), ('INTERMEDIARIOS', inter), ('ASSETS', assets), ('TABELAS', tabelas)]:
        monkeypatch.setattr(comum, atributo, caminho)
    monkeypatch.setattr(graficos, 'ASSETS', assets)
    monkeypatch.setattr(etapa1.nlp_spacy, 'processar', fake_nlp)
    pasta = tmp_path / 'dados/brutos/youtube/execucao'
    escrever_execucao(pasta, 'VS Code é ótimo')
    etapa1.main(pasta, usar_modelo=False, metadados=tmp_path / 'ausente', min_mencoes=1)
    schema = list(pd.read_csv(proc / 'mencoes_ides.csv').columns)
    assert len(pd.read_csv(proc / 'mencoes_ides.csv')) == 1
    assert (assets / 'sentimento_por_ide.png').exists()
    (assets / 'intervalos_positivos_ide.png').write_text('legado')
    (assets / 'arquivo_pessoal.png').write_text('preservar')
    (assets / 'nuvem_pessoal.png').write_text('preservar')
    escrever_execucao(pasta, 'A aula é ótima')
    etapa1.main(pasta, usar_modelo=False, metadados=tmp_path / 'ausente', min_mencoes=1)
    mencoes = pd.read_csv(proc / 'mencoes_ides.csv')
    assert mencoes.empty and list(mencoes.columns) == schema
    assert all(not (tabelas / n).exists() for n in ['resumo_por_ide.csv', 'termos_por_ide.csv', 'exemplos_por_ide.csv'])
    assert all(not (assets / n).exists() for n in ['ides_mais_citadas.png', 'sentimento_por_ide.png', 'intervalos_positivos_ide.png'])
    assert (assets / 'arquivo_pessoal.png').read_text() == 'preservar'
    assert (assets / 'nuvem_pessoal.png').read_text() == 'preservar'
    app = abrir_app(tmp_path)
    assert any(m.label == 'Menções analisadas' and m.value == '0' for m in app.metric)
    assert any('Zero menções' in x.value for x in app.info)
    escrever_execucao(pasta, 'VS Code é ótimo')
    etapa1.main(pasta, usar_modelo=False, metadados=tmp_path / 'ausente', min_mencoes=1)
    app = abrir_app(tmp_path)
    assert any('único vídeo' in str(m.delta) for m in app.metric if m.delta)
    next(w for w in app.slider if w.label == "Mínimo de comentários por IDE").set_value(1).run()
    assert not app.exception, [e.message for e in app.exception]
    assert any('média por vídeo' in c.value for c in app.caption)
    texto = ' '.join(str(x.value) for x in list(app.markdown) + list(app.caption) + list(app.subheader))
    assert 'sobrepõem' not in texto and 'Wilson' not in texto and 'bootstrap' not in texto
    (assets / 'intervalos_positivos_ide.png').write_text('legado')
    etapa1.main(pasta, usar_modelo=False, metadados=tmp_path / 'ausente', min_mencoes=50)
    assert (assets / 'ides_mais_citadas.png').exists()
    assert not (assets / 'sentimento_por_ide.png').exists()
    assert not (assets / 'intervalos_positivos_ide.png').exists()
    escrever_execucao(pasta, 'https://example.com')
    with patch.object(etapa1.AnalisadorSentimento, '_classificar_lexico', side_effect=AssertionError('lote vazio')):
        etapa1.main(pasta, usar_modelo=False, metadados=tmp_path / 'ausente')
    assert pd.read_csv(proc / 'comentarios_sentimento.csv').empty
    assert pd.read_csv(proc / 'mencoes_ides.csv').empty
    app = abrir_app(tmp_path)
    assert any(m.label == 'Menções analisadas' and m.value == '0' for m in app.metric)


def test_fontes_verificadas_e_incompletas(tmp_path):
    pasta = tmp_path / 'execucao'
    escrever_execucao(pasta, 'VS Code ótimo')
    df = comum.carregar_comentarios(pasta)
    descricao = comum.descrever_coleta(df, tmp_path)
    assert all(x in descricao for x in ['1 vídeo(s)', '12/10/2026 UTC', 'ordem=time', 'limite=0', 'api_esgotada'])
    escrever_execucao(pasta, 'VS Code ótimo', encerramento='limite_atingido', limite=5)
    descricao = comum.descrever_coleta(df, tmp_path)
    assert 'limitada ou incompleta' in descricao and 'api_esgotada' not in descricao
    (pasta / 'abcdefghijk.json').unlink()
    assert 'não verificadas' in comum.descrever_coleta(df, tmp_path)
    fixture = comum.carregar_comentarios(ROOT / 'tests/fixtures/execucao_exemplo')
    assert 'não verificadas' in comum.descrever_coleta(fixture, ROOT / 'tests/fixtures')


def test_denominadores_artefatos_versionados():
    df = pd.read_csv(ROOT / 'dados/processados/mencoes_ides.csv')
    resumo = analise_ides.resumo_por_ide(df, n_boot=10).set_index('ide')
    assert resumo.loc['Windsurf', 'n_comentarios'] == 12
    assert resumo.loc['Windsurf', 'n_videos'] == 1
    assert (df.query("ide == 'Windsurf'")['sentimento'] == 'positivo').sum() == 8
    for ide, por_mencao, por_video in [('VS Code', 19.27, 26.90), ('Vim/Neovim', 24.32, 23.87)]:
        assert resumo.loc[ide, 'pct_positivo'] == pytest.approx(por_mencao, abs=.01)
        assert resumo.loc[ide, 'media_videos_positivo'] == pytest.approx(por_video, abs=.01)
    comentarios = pd.read_csv(ROOT / 'dados/processados/comentarios_sentimento.csv')
    descricao = comum.descrever_coleta(comentarios, ROOT / 'dados/brutos/youtube')
    assert all(x in descricao for x in ['21 vídeo(s)', '12/10/2026 UTC', 'ordem=time', 'limite=0', 'api_esgotada'])


def test_painel_denominadores_e_destaque(tmp_path):
    proc = tmp_path / 'dados/processados'
    proc.mkdir(parents=True)
    for nome in ('mencoes_ides.csv', 'comentarios_sentimento.csv'):
        shutil.copy(ROOT / 'dados/processados' / nome, proc / nome)
    app = abrir_app(tmp_path)
    textos = ' '.join(str(x.value) for x in list(app.caption) + list(app.markdown))
    metricas = [(m.label, m.value, m.delta or '') for m in app.metric]
    assert any(label == 'Maior saldo observado' and nome == 'Windsurf' and
               '12 menções' in delta and '1 vídeo' in delta and 'único vídeo' in delta
               for label, nome, delta in metricas)
    tabela = next(d.value for d in app.dataframe if 'Positivas' in d.value.columns).set_index('IDE')
    assert tabela.loc['Windsurf', 'Positivas'] == 8
    assert tabela.loc['Windsurf', 'Menções'] == 12
    assert tabela.loc['Windsurf', 'Cobertura'] == 'único vídeo'
    assert tabela.loc['VS Code', '% positivo'] == pytest.approx(19.27, abs=.01)
    assert tabela.loc['VS Code', '% positivo médio por vídeo'] == pytest.approx(26.90, abs=.01)
    assert tabela.loc['Vim/Neovim', '% positivo'] == pytest.approx(24.32, abs=.01)
    assert tabela.loc['Vim/Neovim', '% positivo médio por vídeo'] == pytest.approx(23.87, abs=.01)
    assert 'vídeos nos quais a IDE aparece' in textos
    assert 'sobrepõem' not in textos and 'Wilson' not in textos and 'bootstrap' not in textos

@pytest.mark.parametrize('valor', [None, 123, 'invalida', '2026-10-12'])
def test_data_incompleta_nao_inventa_cobertura(tmp_path, valor):
    pasta = tmp_path / 'execucao'
    escrever_execucao(pasta, 'Uso VS Code')
    arquivo = pasta / 'manifesto.json'
    dados = json.loads(arquivo.read_text())
    dados['iniciada_em'] = valor
    arquivo.write_text(json.dumps(dados))
    fonte = pd.DataFrame({'execucao': ['execucao'], 'video_id': ['abcdefghijk']})
    assert 'não verificadas' in comum.descrever_coleta(fonte, tmp_path)


@pytest.mark.parametrize('com_mencoes', [True, False])
def test_painel_data_nula_com_e_sem_mencoes(tmp_path, com_mencoes):
    proc = tmp_path / 'dados/processados'
    proc.mkdir(parents=True)
    comentarios = pd.read_csv(ROOT / 'dados/processados/comentarios_sentimento.csv')
    mencoes = pd.read_csv(ROOT / 'dados/processados/mencoes_ides.csv')
    comentarios.to_csv(proc / 'comentarios_sentimento.csv', index=False)
    (mencoes if com_mencoes else mencoes.iloc[:0]).to_csv(proc / 'mencoes_ides.csv', index=False)
    pasta = tmp_path / 'dados/brutos/youtube' / comentarios['execucao'].iloc[0]
    pasta.mkdir(parents=True)
    (pasta / 'manifesto.json').write_text(json.dumps({'iniciada_em': None, 'resultados': []}))
    app = abrir_app(tmp_path)
    assert any('não verificadas' in c.value for c in app.caption)
