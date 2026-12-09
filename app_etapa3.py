"""Exploração dos resultados locais de áudio e inspeção visual da Etapa 3."""
import json
from pathlib import Path, PureWindowsPath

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


ids = set()
if PASTA.exists():
    for padrao, sufixo in (("*_manifesto.json", "_manifesto.json"), ("*_segmentos.csv", "_segmentos.csv")):
        ids.update(p.name[:-len(sufixo)] for p in PASTA.glob(padrao))
if not ids:
    st.info("Nenhum resultado encontrado. Execute a Etapa 3 e recarregue a página.")
    st.stop()

def prioridade(identificador):
    try:
        dados = json.loads((PASTA / f"{identificador}_manifesto.json").read_text(encoding="utf-8"))
        atual = isinstance(dados.get("transcricao"), dict) and bool(dados["transcricao"].get("modelo")) and isinstance(dados.get("visual"), dict)
        return (not atual, identificador)
    except (OSError, ValueError, AttributeError):
        return (True, identificador)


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
    st.warning("Resultado legado não validado: modelo e origem não estão comprovados.")
st.subheader(str(manifesto.get("nome_video") or escolhido))
if isinstance(transcricao, dict):
    st.caption(f"Transcrição: modelo {transcricao.get('modelo') or 'não informado'} · dispositivo {transcricao.get('device') or 'não informado'}")

# Nome convencional permite consultar CSV legado, sem confiar em caminhos Windows do manifesto.
segmentos_path = caminho_relativo(manifesto.get("arquivo_segmentos")) if not legado else PASTA / f"{escolhido}_segmentos.csv"
segmentos = ler_csv(segmentos_path, {"inicio_segundos", "fim_segundos", "texto", "sentimento"})
audio = caminho_relativo(manifesto.get("arquivo_audio")) if not legado else PASTA / f"{escolhido}.wav"
if audio and audio.is_file():
    try:
        st.audio(audio.read_bytes())
    except Exception as erro:
        st.warning(f"Áudio indisponível: {erro}.")
else:
    st.info("Áudio indisponível para reprodução local.")

aba_audio, aba_visual = st.tabs(["Transcrição e sentimento", "Quadros e medidas visuais"])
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
