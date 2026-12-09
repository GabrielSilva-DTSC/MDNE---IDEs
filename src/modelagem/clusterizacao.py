"""Agrupa embeddings de conteúdo já gerados, associando-os por comentario_id."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans


def _ids_unicos(valores, origem):
    ids = pd.Series(valores, dtype="string")
    if ids.isna().any() or ids.str.strip().eq("").any():
        raise ValueError(f"{origem}: IDs ausentes ou vazios")
    if ids.duplicated().any():
        raise ValueError(f"{origem}: IDs duplicados")
    return ids


def clusterizar(comentarios, ids, embeddings, n_clusters=8, seed=42):
    """Retorna comentários e exemplos próximos ao centroide; sentimento não entra no modelo."""
    obrigatorias = {"comentario_id", "sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"}
    ausentes = obrigatorias - set(comentarios.columns)
    if ausentes:
        raise ValueError(f"CSV: colunas ausentes: {', '.join(sorted(ausentes))}")
    tabela = comentarios.copy().reset_index(drop=True)
    tabela["comentario_id"] = _ids_unicos(tabela["comentario_id"], "CSV")
    ids = _ids_unicos(ids, "NPZ")
    vetores = np.asarray(embeddings)
    if vetores.ndim != 2 or len(vetores) != len(ids) or vetores.shape[1] == 0:
        raise ValueError("NPZ: dimensões de embeddings incompatíveis com IDs")
    if not np.issubdtype(vetores.dtype, np.number) or np.issubdtype(vetores.dtype, np.complexfloating):
        raise ValueError("NPZ: embeddings devem ser numéricos reais")
    # Ordenação por ID torna a inicialização independente da ordem do CSV e do NPZ.
    indice = pd.Series(np.arange(len(ids)), index=ids)
    tabela["cluster_id"] = pd.array([pd.NA] * len(tabela), dtype="Int64")
    tabela["status_cluster"] = "embedding_ausente"
    associados = tabela["comentario_id"].isin(indice.index)
    ordenados = tabela.loc[associados].sort_values("comentario_id").index
    matriz = vetores[indice.loc[tabela.loc[ordenados, "comentario_id"]].to_numpy()].astype(np.float64)
    normas = np.linalg.norm(matriz, axis=1)
    validos = np.isfinite(matriz).all(axis=1) & np.isfinite(normas) & (normas > 0)
    tabela.loc[ordenados[~validos], "status_cluster"] = "embedding_invalido"
    matriz = matriz[validos] / normas[validos, None]
    indices_validos = ordenados[validos]
    if not isinstance(n_clusters, int) or n_clusters < 2 or len(matriz) < n_clusters:
        raise ValueError("n_clusters deve ser >= 2 e não exceder o número de vetores válidos")
    if len(np.unique(matriz, axis=0)) < n_clusters:
        raise ValueError("Vetores distintos insuficientes para o número de clusters")
    modelo = KMeans(n_clusters=n_clusters, random_state=seed, n_init=10, algorithm="lloyd")
    rotulos = modelo.fit_predict(matriz)
    tabela.loc[indices_validos, "cluster_id"] = rotulos
    tabela.loc[indices_validos, "status_cluster"] = "agrupado"
    distancias = np.linalg.norm(matriz - modelo.cluster_centers_[rotulos], axis=1)
    exemplos = tabela.loc[indices_validos].copy()
    exemplos["distancia_centroide"] = distancias
    exemplos = (exemplos.sort_values(["cluster_id", "distancia_centroide", "comentario_id"])
                .groupby("cluster_id", sort=True).head(3))
    return tabela, exemplos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path("dados/processados/comentarios_etapa2.csv"))
    parser.add_argument("--npz", type=Path, default=Path("dados/processados/comentarios_etapa2_embeddings.npz"))
    parser.add_argument("--saida", type=Path, default=Path("dados/processados/comentarios_cluster.csv"))
    parser.add_argument("--clusters", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    df = pd.read_csv(args.csv, dtype={"comentario_id": "string"}, keep_default_na=False)
    with np.load(args.npz, allow_pickle=False) as arquivo:
        resultado, exemplos = clusterizar(df, arquivo["ids"], arquivo["embeddings"], args.clusters, args.seed)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(args.saida, index=False, encoding="utf-8-sig")
    exemplos.to_csv(args.saida.with_name(args.saida.stem + "_exemplos.csv"), index=False, encoding="utf-8-sig")
    print(resultado["status_cluster"].value_counts().to_string())
    print(resultado.groupby("cluster_id").size().to_string())


if __name__ == "__main__":
    main()
