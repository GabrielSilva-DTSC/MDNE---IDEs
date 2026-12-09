"""Exploração dos resultados locais de áudio e inspeção visual da Etapa 3."""
import json
import hashlib
from pathlib import Path, PureWindowsPath

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.interface import CORES_SENTIMENTO, aplicar_estilos, tema_grafico_escuro

PASTA = Path(__file__).resolve().parent / "dados" / "processados" / "etapa3"
st.set_page_config(page_title="Etapa 3 — áudio e vídeo", layout="wide")
aplicar_estilos()
st.title("Etapa 3 — áudio e vídeo")
st.caption("Transcrição, sentimento e medidas visuais. Os tempos são relativos ao arquivo processado; as análises são estimativas.")


def caminho_relativo(valor):
    if not isinstance(valor, str) or not valor or PureWindowsPath(valor).is_absolute() or "\\" in valor:
        return None
    raiz = PASTA.resolve()
    caminho = (raiz / valor).resolve()
    return caminho if caminho.is_relative_to(raiz) else None


def ler_csv(caminho, campos):
    try:
        if caminho is None or not caminho.is_file():
            raise ValueError("arquivo ausente ou caminho inválido")
        dados = pd.read_csv(caminho, encoding="utf-8-sig")
        if not campos.issubset(dados.columns):
            raise ValueError("colunas necessárias ausentes")
        return dados
    except Exception as erro:
        st.warning(f"Não foi possível ler {caminho.name if caminho else 'o arquivo'}: {erro}.")
        return None


def carregar_mapa(identificador, origem):
    """Valida os artefatos antes de associar coordenadas à fonte selecionada."""
    meta_path = caminho_relativo(f"{identificador}_segmentos_semantica.json")
    cluster_esperado = caminho_relativo(f"{identificador}_segmentos_clusters.csv")
    if meta_path is None or not meta_path.is_file() or cluster_esperado is None or not cluster_esperado.is_file():
        raise ValueError("artefatos do mapa ausentes")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    campos_meta = {"origem_csv", "origem_sha256", "arquivo_clusters", "modelo_embedding", "seed", "clusters", "quantidade_segmentos", "status", "limitacoes"}
    if not isinstance(meta, dict) or not campos_meta.issubset(meta):
        raise ValueError("metadados incompletos")
    if (meta["status"] != "ok" or not isinstance(meta["modelo_embedding"], str) or not meta["modelo_embedding"].strip()
            or not isinstance(meta["limitacoes"], str) or not meta["limitacoes"].strip()
            or type(meta["seed"]) is not int or type(meta["clusters"]) is not int or meta["clusters"] < 1
            or type(meta["quantidade_segmentos"]) is not int or meta["quantidade_segmentos"] < 1):
        raise ValueError("metadados inválidos ou processamento incompleto")
    if origem is None or not origem.is_file() or caminho_relativo(meta["origem_csv"]) != origem.resolve():
        raise ValueError("origem do mapa difere do CSV selecionado ou caminho inválido")
    if caminho_relativo(meta["arquivo_clusters"]) != cluster_esperado:
        raise ValueError("caminho do arquivo de clusters inválido")
    if hashlib.sha256(origem.read_bytes()).hexdigest() != meta["origem_sha256"]:
        raise ValueError("hash da origem alterado")

    fonte = pd.read_csv(origem, encoding="utf-8-sig", dtype={"video_id": "string", "segmento": "string"})
    mapa = pd.read_csv(cluster_esperado, encoding="utf-8-sig", dtype={"segmento_id": "string", "cluster_id": "string"})
    campos_fonte = {"video_id", "segmento", "texto", "inicio_segundos", "fim_segundos", "sentimento", "score"}
    campos_mapa = campos_fonte | {"segmento_id", "cluster_id", "status_cluster", "pca_1", "pca_2"}
    if not campos_fonte.issubset(fonte.columns) or not campos_mapa.issubset(mapa.columns):
        raise ValueError("colunas necessárias ausentes")
    video = fonte["video_id"]
    numero = fonte["segmento"]
    if video.isna().any() or not video.eq(identificador).all() or not numero.str.fullmatch(r"[1-9][0-9]*", na=False).all():
        raise ValueError("identificação dos segmentos da fonte inválida")
    fonte["segmento_id"] = video + ":" + numero
    for tabela in (fonte, mapa):
        ids_mapa = tabela["segmento_id"]
        if ids_mapa.isna().any() or ids_mapa.str.strip().eq("").any() or ids_mapa.duplicated().any():
            raise ValueError("IDs de segmentos ausentes ou duplicados")
    if len(fonte) != meta["quantidade_segmentos"] or len(mapa) != len(fonte) or set(fonte["segmento_id"]) != set(mapa["segmento_id"]):
        raise ValueError("IDs ou quantidade não correspondem à fonte")
    estados = {"agrupado", "texto_vazio", "embedding_ausente", "embedding_invalido", "vetores_insuficientes"}
    if mapa["status_cluster"].isna().any() or not mapa["status_cluster"].isin(estados).all():
        raise ValueError("status de cluster inválido")
    agrupado = mapa["status_cluster"].eq("agrupado")
    grupos = mapa.loc[agrupado, "cluster_id"]
    if (not grupos.str.fullmatch(r"(?:0|[1-9][0-9]*)", na=False).all()
            or any(int(g) >= meta["clusters"] for g in grupos)
            or mapa.loc[~agrupado, "cluster_id"].notna().any()):
        raise ValueError("IDs de cluster inválidos")
    for eixo in ("pca_1", "pca_2"):
        mapa[eixo] = pd.to_numeric(mapa[eixo], errors="coerce")
        if not np.isfinite(mapa.loc[agrupado, eixo]).all():
            raise ValueError("coordenadas de segmentos agrupados inválidas")
    pontos = fonte.merge(mapa[["segmento_id", "cluster_id", "status_cluster", "pca_1", "pca_2"]],
                         on="segmento_id", how="inner", validate="one_to_one")
    return pontos, meta


ids = set()
if PASTA.exists():
    for padrao, sufixo in (("*_manifesto.json", "_manifesto.json"), ("*_segmentos.csv", "_segmentos.csv")):
        ids.update(p.name[:-len(sufixo)] for p in PASTA.glob(padrao))
if not ids:
    st.info("Nenhum resultado encontrado. Execute a Etapa 3 e recarregue a página.")
    st.stop()

def prioridade(identificador):
    origem = caminho_relativo(f"{identificador}_segmentos.csv")
    try:
        dados = json.loads((PASTA / f"{identificador}_manifesto.json").read_text(encoding="utf-8"))
        atual = isinstance(dados.get("transcricao"), dict) and bool(dados["transcricao"].get("modelo")) and isinstance(dados.get("visual"), dict)
        if isinstance(dados.get("transcricao"), dict) and isinstance(dados.get("visual"), dict):
            origem = caminho_relativo(dados.get("arquivo_segmentos"))
    except (OSError, ValueError, AttributeError):
        atual = False
    try:
        carregar_mapa(identificador, origem)
        tem_mapa = True
    except (OSError, ValueError, TypeError, KeyError, pd.errors.ParserError):
        tem_mapa = False
    return (not tem_mapa, not atual, identificador)


with st.sidebar:
    st.header("Filtros")
    escolhido = st.selectbox("Arquivo processado", sorted(ids, key=prioridade))
manifesto_path = PASTA / f"{escolhido}_manifesto.json"
manifesto = {}
if manifesto_path.exists():
    try:
        manifesto = json.loads(manifesto_path.read_text(encoding="utf-8"))
        if not isinstance(manifesto, dict):
            raise ValueError("manifesto não é um objeto")
    except (OSError, ValueError) as erro:
        st.warning(f"Manifesto inválido: {erro}.")
        manifesto = {}
else:
    st.warning("Manifesto ausente; origem e método não podem ser verificados.")
transcricao = manifesto.get("transcricao")
visual = manifesto.get("visual")
legado = not isinstance(transcricao, dict) or not isinstance(visual, dict)
if legado:
    st.warning("Resultado legado não validado: modelo de transcrição e método de sentimento não registrados; a origem da transcrição não está comprovada. Os metadados do mapa são verificados separadamente.")
st.subheader(str(manifesto.get("nome_video") or escolhido))
if isinstance(transcricao, dict):
    st.caption(f"Transcrição: modelo {transcricao.get('modelo') or 'não informado'} · dispositivo {transcricao.get('device') or 'não informado'}")

# Nome convencional permite consultar CSV legado, sem confiar em caminhos Windows do manifesto.
segmentos_path = caminho_relativo(manifesto.get("arquivo_segmentos")) if not legado else caminho_relativo(f"{escolhido}_segmentos.csv")
segmentos = ler_csv(segmentos_path, {"inicio_segundos", "fim_segundos", "texto", "sentimento"})
audio = caminho_relativo(manifesto.get("arquivo_audio")) if not legado else PASTA / f"{escolhido}.wav"
if audio and audio.is_file():
    try:
        st.audio(audio.read_bytes())
    except Exception as erro:
        st.warning(f"Áudio indisponível: {erro}.")
else:
    st.info("Áudio indisponível para reprodução local.")

aba_audio, aba_mapa, aba_visual = st.tabs(["Transcrição e sentimento", "Mapa semântico / Clusters dos segmentos", "Quadros e medidas visuais"])
with aba_audio:
    if segmentos is None or segmentos.empty:
        st.info("Nenhum segmento disponível para este arquivo.")
    else:
        segmentos = segmentos.copy()
        segmentos["sentimento"] = segmentos["sentimento"].fillna("sem classificação").replace("", "sem classificação")
        opcoes = sorted(segmentos["sentimento"].astype(str).unique())
        with st.sidebar:
            sentimentos = st.multiselect("Sentimentos", opcoes, default=opcoes)
        filtrado = segmentos[segmentos["sentimento"].isin(sentimentos)]
        if filtrado.empty:
            st.info("Nenhum segmento corresponde aos filtros. Selecione ao menos um sentimento.")
        else:
            st.metric("Segmentos", len(filtrado))
            contagem = filtrado["sentimento"].value_counts().rename_axis("Sentimento").reset_index(name="Segmentos")
            fig = px.bar(contagem, x="Sentimento", y="Segmentos", color="Sentimento", color_discrete_map=CORES_SENTIMENTO)
            tema_grafico_escuro(fig)
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, width="stretch", theme=None)
            colunas = [c for c in ["inicio_segundos", "fim_segundos", "texto", "sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"] if c in filtrado]
            if "metodo_sentimento" not in filtrado:
                st.warning("Método de sentimento não registrado.")
            st.dataframe(filtrado[colunas].sort_values("inicio_segundos"), hide_index=True, width="stretch")
            st.download_button("Baixar segmentos filtrados (CSV)", filtrado.to_csv(index=False).encode("utf-8-sig"), "segmentos.csv", "text/csv")
    st.caption("Transcrição e sentimento podem conter erros; compare com o áudio.")

with aba_mapa:
    st.subheader("Mapa semântico dos segmentos")
    st.caption("Embeddings do texto da transcrição, não da acústica. A PCA é uma aproximação em duas dimensões; o K-means foi ajustado no espaço original de 384 dimensões, antes dos filtros. Os grupos são exploratórios.")
    try:
        pontos, meta_mapa = carregar_mapa(escolhido, segmentos_path)
    except (OSError, ValueError, TypeError, KeyError, pd.errors.ParserError) as erro:
        st.info(f"Mapa indisponível: {erro}. O mapa existente está disponível apenas para a versão completa; para outra origem, gere os artefatos correspondentes e atualizados.")
    else:
        pontos["sentimento"] = pontos["sentimento"].fillna("sem classificação").replace("", "sem classificação")
        pontos = pontos[pontos["status_cluster"] == "agrupado"].copy()
        ids_clusters = sorted(pontos["cluster_id"].unique(), key=int)
        paleta = ["#FF8B5B", "#77C9B3", "#AFC9FF", "#E7B5F0", "#F6D478", "#FA9EAF", "#A9D887", "#8AD6E5", "#D5B29A", "#BDB6FF", "#F4AA72", "#8BD1C1"]
        cores = {ident: paleta[i % len(paleta)] for i, ident in enumerate(ids_clusters)}
        with st.sidebar:
            clusters_selecionados = st.multiselect("Clusters dos segmentos", ids_clusters, default=ids_clusters)
        pontos_filtrados = pontos[pontos["sentimento"].isin(sentimentos) & pontos["cluster_id"].isin(clusters_selecionados)]
        st.caption(f"Mostrando {len(pontos_filtrados)} de {len(pontos)} segmentos agrupados; {meta_mapa['quantidade_segmentos']} segmentos na origem.")
        st.caption(f"Modelo de embedding: {meta_mapa['modelo_embedding']} · seed {meta_mapa['seed']} · {meta_mapa['limitacoes']}")
        if pontos_filtrados.empty:
            st.info("Nenhum segmento agrupado corresponde aos filtros atuais.")
        else:
            fig_mapa = px.scatter(pontos_filtrados, x="pca_1", y="pca_2", color="cluster_id", color_discrete_map=cores,
                                  category_orders={"cluster_id": ids_clusters}, labels={"cluster_id": "Cluster", "pca_1": "PCA 1", "pca_2": "PCA 2"},
                                  hover_data={"segmento_id": True, "inicio_segundos": True, "fim_segundos": True, "texto": True, "sentimento": True, "pca_1": False, "pca_2": False},
                                  opacity=0.85, title="Projeção PCA dos segmentos por cluster")
            fig_mapa.update_traces(marker={"size": 8, "line": {"width": 0.6, "color": "#23040D"}})
            tema_grafico_escuro(fig_mapa)
            st.plotly_chart(fig_mapa, width="stretch", theme=None, key="mapa_segmentos")

with aba_visual:
    if not isinstance(visual, dict):
        st.info("Análise visual não registrada no manifesto.")
    else:
        estado = visual.get("estado")
        st.caption(f"Estado: {estado or 'não informado'} · {visual.get('metodo') or 'Método não informado'}")
        st.caption(str(visual.get("limitacoes") or "As medidas descrevem aparência; não identificam objetos ou conteúdo."))
        if estado in ("sem_video", "sem_quadros"):
            st.info("Sem vídeo nesta entrada." if estado == "sem_video" else "Nenhum quadro foi extraído.")
        else:
            campos = {"arquivo", "timestamp_segundos", "largura", "altura", "media_r", "media_g", "media_b", "brilho_medio", "sha256"}
            quadros = ler_csv(caminho_relativo(visual.get("arquivo_quadros")), campos)
            if quadros is None or quadros.empty:
                st.info("Nenhum quadro disponível.")
            else:
                for _, quadro in quadros.iterrows():
                    imagem = caminho_relativo(quadro["arquivo"])
                    st.markdown(f"**Tempo solicitado: {quadro['timestamp_segundos']} s**")
                    if imagem and imagem.is_file():
                        try:
                            st.image(imagem.read_bytes(), width="stretch")
                        except Exception as erro:
                            st.warning(f"Quadro indisponível: {erro}.")
                    else:
                        st.warning("Imagem do quadro ausente ou caminho inválido.")
                    st.dataframe(pd.DataFrame([quadro.drop(labels=["arquivo"])]), hide_index=True, width="stretch")
