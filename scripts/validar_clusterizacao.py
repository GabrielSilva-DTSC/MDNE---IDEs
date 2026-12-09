"""Audita os resultados existentes contra a Etapa 2 e as coletas consolidadas."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd

from src.comum import carregar_coletas


def main():
    pasta = Path("dados/processados")
    etapa2 = pd.read_csv(pasta / "comentarios_etapa2.csv", dtype=str, keep_default_na=False)
    grupos = pd.read_csv(pasta / "comentarios_cluster.csv", dtype=str, keep_default_na=False)
    brutos = carregar_coletas().fillna("").astype(str)
    pares = etapa2.merge(brutos[["comentario_id", "texto", "video_id", "execucao"]],
                         on="comentario_id", how="outer", suffixes=("_etapa2", "_bruto"),
                         indicator=True, validate="one_to_one")
    print("Associação Etapa 2/coletas:", pares["_merge"].value_counts().to_dict())
    assert pares["_merge"].eq("both").all(), "IDs diferem das coletas"
    for coluna in ("texto", "video_id", "execucao"):
        a, b = pares[coluna + "_etapa2"], pares[coluna + "_bruto"]
        divergencias = (a != b).sum()
        if coluna == "texto":
            a, b = a.str.replace("\r\n", "\n", regex=False), b.str.replace("\r\n", "\n", regex=False)
        print(f"{coluna}: {divergencias} diferenças exatas; {(a != b).sum()} após normalização")
        assert a.equals(b), f"{coluna} diverge das coletas"
    campos = ["sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"]
    checagem = etapa2[["comentario_id", *campos]].merge(grupos[["comentario_id", *campos]],
                                                        on="comentario_id", how="outer", indicator=True,
                                                        suffixes=("_etapa2", "_cluster"), validate="one_to_one")
    assert checagem["_merge"].eq("both").all()
    for coluna in campos:
        assert checagem[coluna + "_etapa2"].equals(checagem[coluna + "_cluster"]), coluna
    print("Métodos:", etapa2.metodo_sentimento.value_counts(dropna=False).to_dict())
    print("Sentimentos:", etapa2.sentimento.value_counts(dropna=False).to_dict())
    print("Status:", grupos.status_cluster.value_counts(dropna=False).to_dict())
    print("Distribuição de sentimento por grupo (coluna vazia = sem classificação):")
    print(pd.crosstab(grupos.cluster_id, grupos.sentimento).to_string())


if __name__ == "__main__":
    main()
