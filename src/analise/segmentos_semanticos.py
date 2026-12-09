"""Embeddings de texto transcrito, clusters e projeção PCA para segmentos de áudio."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

from src.modelagem.embeddings import GeradorEmbeddings, MODELO_PADRAO

ENTRADA_PADRAO = Path('dados/processados/etapa3/80dsWdiatrQ_segmentos.csv')


def preparar_segmentos(df):
    faltam = {'video_id', 'segmento', 'texto'} - set(df.columns)
    if faltam:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(sorted(faltam))}")
    resultado = df.copy().reset_index(drop=True)
    video = resultado['video_id'].astype('string')
    numero = resultado['segmento'].astype('string')
    if video.isna().any() or video.str.strip().eq('').any() or video.str.contains(':', regex=False, na=False).any():
        raise ValueError('video_id ausente, vazio ou contém dois-pontos')
    if numero.isna().any() or not numero.str.fullmatch(r'[1-9][0-9]*', na=False).all():
        raise ValueError('segmento deve ser inteiro positivo')
    resultado['segmento_id'] = video + ':' + numero
    if resultado['segmento_id'].duplicated().any():
        raise ValueError('segmento_id duplicado')
    return resultado


def calcular_mapa(df, ids, embeddings, clusters=2, seed=42):
    """Associa vetores por ID e ajusta apenas conteúdo, sem usar dados de sentimento."""
    if not isinstance(clusters, int) or clusters < 2:
        raise ValueError('clusters deve ser inteiro >= 2')
    resultado = preparar_segmentos(df)
    ids = pd.Series(ids, dtype='string')
    if ids.isna().any() or ids.str.strip().eq('').any() or ids.duplicated().any():
        raise ValueError('IDs de embeddings vazios ou duplicados')
    vetores = np.asarray(embeddings)
    if vetores.ndim != 2 or len(vetores) != len(ids):
        raise ValueError('Dimensões de embeddings incompatíveis com IDs')
    if not np.issubdtype(vetores.dtype, np.number) or np.issubdtype(vetores.dtype, np.complexfloating):
        raise ValueError('Embeddings devem ser numéricos reais')
    resultado['cluster_id'] = pd.array([pd.NA] * len(resultado), dtype='Int64')
    resultado['status_cluster'] = 'embedding_ausente'
    resultado['pca_1'] = np.nan
    resultado['pca_2'] = np.nan
    texto = resultado['texto'].astype('string')
    vazio = texto.isna() | texto.str.strip().eq('').fillna(True)
    resultado.loc[vazio, 'status_cluster'] = 'texto_vazio'
    indice = pd.Series(np.arange(len(ids)), index=ids)
    associados = ~vazio & resultado['segmento_id'].isin(indice.index)
    ordenados = resultado.loc[associados].sort_values('segmento_id').index
    matriz = vetores[indice.loc[resultado.loc[ordenados, 'segmento_id']].to_numpy()].astype(np.float64)
    normas = np.linalg.norm(matriz, axis=1)
    validos = np.isfinite(matriz).all(axis=1) & np.isfinite(normas) & (normas > 0)
    resultado.loc[ordenados[~validos], 'status_cluster'] = 'embedding_invalido'
    matriz = matriz[validos] / normas[validos, None]
    indices = ordenados[validos]
    if len(matriz) < clusters or matriz.shape[1] < 2 or len(np.unique(matriz, axis=0)) < clusters:
        resultado.loc[indices, 'status_cluster'] = 'vetores_insuficientes'
        return resultado, 'vetores_insuficientes'
    grupos = KMeans(n_clusters=clusters, random_state=seed, n_init=10, algorithm='lloyd').fit_predict(matriz)
    coords = PCA(n_components=2, svd_solver='full').fit_transform(matriz)
    resultado.loc[indices, 'cluster_id'] = grupos
    resultado.loc[indices, 'pca_1'] = coords[:, 0]
    resultado.loc[indices, 'pca_2'] = coords[:, 1]
    resultado.loc[indices, 'status_cluster'] = 'agrupado'
    return resultado, 'ok'


def executar(entrada, saida, gerador, clusters=2, seed=42):
    """Gera artefatos a partir de CSV; gerador é carregado pelo CLI sob demanda."""
    entrada, saida = Path(entrada), Path(saida)
    bruto = entrada.read_bytes()
    df = pd.read_csv(io.BytesIO(bruto), dtype={'video_id': 'string', 'segmento': 'string'}, keep_default_na=False)
    preparado = preparar_segmentos(df)
    ordenado = preparado.sort_values('segmento_id')
    texto = ordenado['texto'].astype('string')
    selecionados = ordenado.loc[texto.notna() & texto.str.strip().ne('').fillna(False)]
    ids = selecionados['segmento_id'].tolist()
    vetores = np.asarray(gerador.gerar(selecionados['texto'].tolist())) if ids else np.empty((0, 0), dtype=np.float32)
    resultado, estado = calcular_mapa(df, ids, vetores, clusters=clusters, seed=seed)
    saida.mkdir(parents=True, exist_ok=True)
    prefixo = entrada.stem
    npz = saida / (prefixo + '_embeddings.npz')
    csv = saida / (prefixo + '_clusters.csv')
    meta = saida / (prefixo + '_semantica.json')
    gerador.salvar(npz, ids, vetores)
    resultado.to_csv(csv, index=False, encoding='utf-8-sig')
    manifesto = {'origem_csv': Path(os.path.relpath(entrada.resolve(), saida.resolve())).as_posix(),
                 'origem_sha256': hashlib.sha256(bruto).hexdigest(), 'arquivo_embeddings': npz.name,
                 'arquivo_clusters': csv.name, 'metodo': 'K-means em embeddings de texto L2 normalizados; PCA 2D',
                 'modelo_embedding': gerador.nome_modelo, 'seed': seed, 'clusters': clusters,
                 'quantidade_segmentos': len(resultado), 'status': estado,
                 'distribuicao_status': resultado['status_cluster'].value_counts().to_dict(),
                 'limitacoes': 'Transcrição automática; agrupamento exploratório sem validação humana, não é áudio acústico.'}
    meta.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding='utf-8')
    return resultado, manifesto


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entrada', type=Path, default=ENTRADA_PADRAO)
    parser.add_argument('--saida', type=Path)
    parser.add_argument('--clusters', type=int, default=2)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--modelo-embedding', default=MODELO_PADRAO)
    args = parser.parse_args()
    gerador = GeradorEmbeddings(modelo=args.modelo_embedding, device='cpu')
    resultado, manifesto = executar(args.entrada, args.saida or args.entrada.parent, gerador, args.clusters, args.seed)
    print(f"estado={manifesto['status']} segmentos={len(resultado)}")
    print(resultado.groupby('cluster_id').size().to_string())


if __name__ == '__main__':
    main()
