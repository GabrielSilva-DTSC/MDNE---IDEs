"""Painel Streamlit da Etapa 3 — análise de áudio e vídeo."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parent
Pasta = RAIZ / "dados" / "processados" / "etapa3"

st.set_page_config(page_title="Etapa 3 — áudio e vídeo", layout="wide")
st.title("Etapa 3 — análise de áudio e vídeo")
st.caption("Transcrição por segmentos, seguida de análise de sentimentos. Os modelos e o processamento são executados localmente.")

arquivos = sorted(Pasta.glob("*_segmentos.csv")) if Pasta.exists() else []
if not arquivos:
    st.info("Nenhuma transcrição encontrada. Rode `python etapa3.py --arquivo-video seu_video.mp4` primeiro.")
    st.stop()

frames = [pd.read_csv(arquivo, encoding="utf-8-sig") for arquivo in arquivos]
df = pd.concat(frames, ignore_index=True)

with st.sidebar:
    st.header("Filtros")
    videos = st.multiselect("Vídeos", df["nome_video"].unique().tolist(), default=df["nome_video"].unique().tolist())
    if "sentimento" in df:
        sentimentos = st.multiselect("Sentimentos", df["sentimento"].dropna().unique().tolist(),
                                     default=df["sentimento"].dropna().unique().tolist())
    else:
        sentimentos = []

filtrado = df[df["nome_video"].isin(videos)].copy()
if sentimentos:
    filtrado = filtrado[filtrado["sentimento"].isin(sentimentos)]

c1, c2, c3 = st.columns(3)
c1.metric("Segmentos", f"{len(filtrado):,}".replace(",", "."))
c2.metric("Vídeos", filtrado["nome_video"].nunique())
c3.metric("Tempo coberto", f"{filtrado['fim_segundos'].max() / 60:.1f} min" if len(filtrado) else "0 min")

aba_timeline, aba_textos, aba_sobre = st.tabs(["Linha do tempo", "Transcrição", "Método"])

with aba_timeline:
    if filtrado.empty:
        st.info("Nenhum segmento corresponde aos filtros.")
    else:
        contagem = filtrado["sentimento"].value_counts().reset_index()
        contagem.columns = ["Sentimento", "Segmentos"]
        fig = go.Figure(go.Bar(x=contagem["Segmentos"], y=contagem["Sentimento"], orientation="h"))
        fig.update_layout(title="Sentimentos por segmento", template="plotly_white", height=360)
        st.plotly_chart(fig, width="stretch")

        timeline = filtrado.copy()
        timeline["minuto"] = timeline["inicio_segundos"] / 60
        fig = go.Figure()
        for sentimento in timeline["sentimento"].dropna().unique():
            parte = timeline[timeline["sentimento"] == sentimento]
            fig.add_trace(go.Scatter(x=parte["minuto"], y=[sentimento] * len(parte),
                                     mode="markers", name=str(sentimento),
                                     text=parte["texto"], hovertemplate="%{x:.1f} min<br>%{text}<extra></extra>"))
        fig.update_layout(title="Segmentos ao longo do vídeo", template="plotly_white", height=420,
                          xaxis_title="Minuto")
        st.plotly_chart(fig, width="stretch")

with aba_textos:
    st.dataframe(filtrado.sort_values(["nome_video", "inicio_segundos"]), hide_index=True, width="stretch")
    st.download_button("Baixar segmentos (CSV)", filtrado.to_csv(index=False).encode("utf-8-sig"),
                       "etapa3_segmentos.csv", "text/csv")

with aba_sobre:
    st.markdown("""
**Fluxo da Etapa 3**

1. Recebe um vídeo/áudio local ou baixa uma fonte quando `yt-dlp` está disponível.
2. Extrai áudio mono a 16 kHz com FFmpeg.
3. Segmenta a fala com Whisper.
4. Classifica o sentimento de cada segmento.
5. Exporta CSV e manifesto JSON para conferir a origem e os resultados.

O sentimento é descritivo e pode errar em sarcasmo, ambiguidade ou áudio com ruído. Sempre compare com uma amostra ouvida manualmente.
""")
