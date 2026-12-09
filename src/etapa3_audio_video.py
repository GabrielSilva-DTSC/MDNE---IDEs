"""Utilitários e pipeline da Etapa 3: áudio, vídeo e transcrição."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Iterable, Protocol

import pandas as pd


class Transcritor(Protocol):
    def transcrever(self, caminho: Path, idioma: str | None = None) -> list[dict]: ...


class ErroEtapa3(RuntimeError):
    pass


def extrair_id_video(valor: str) -> str:
    valor = valor.strip()
    direto = re.fullmatch(r"[A-Za-z0-9_-]{11}", valor)
    if direto:
        return valor
    match = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/|/embed/|/live/)([A-Za-z0-9_-]{11})", valor)
    if not match:
        raise ValueError(f"Link ou ID de vídeo inválido: {valor!r}")
    return match.group(1)


def verificar_ffmpeg() -> str:
    caminho = shutil.which("ffmpeg")
    if not caminho:
        raise ErroEtapa3("FFmpeg não encontrado. Instale-o e confirme `ffmpeg -version` no terminal.")
    return caminho


def extrair_audio(video: Path, destino: Path) -> Path:
    """Extrai um WAV mono de 16 kHz, formato adequado para Whisper."""
    verificar_ffmpeg()
    destino.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
        "-c:a", "pcm_s16le", str(destino),
    ], check=True, capture_output=True, text=True)
    if not destino.exists():
        raise ErroEtapa3("A extração terminou, mas o arquivo de áudio não foi criado.")
    return destino


class WhisperTranscritor:
    """Adaptador opcional; o pacote openai-whisper é carregado sob demanda."""

    def __init__(self, modelo: str = "small"):
        self.modelo_nome = modelo
        self.modelo = None

    def transcrever(self, caminho: Path, idioma: str | None = None) -> list[dict]:
        try:
            import whisper
        except ImportError as erro:
            raise ErroEtapa3(
                "Whisper não está instalado. Execute `python -m pip install openai-whisper`."
            ) from erro
        if self.modelo is None:
            self.modelo = whisper.load_model(self.modelo_nome)
        opcoes = {"task": "transcribe", "verbose": False}
        if idioma:
            opcoes["language"] = idioma
        resultado = self.modelo.transcribe(str(caminho), **opcoes)
        segmentos = []
        for item in resultado.get("segments", []):
            texto = str(item.get("text", "")).strip()
            if texto:
                segmentos.append({
                    "inicio": float(item.get("start", 0.0)),
                    "fim": float(item.get("end", 0.0)),
                    "texto": texto,
                })
        return segmentos


def baixar_video(url: str, destino: Path) -> Path:
    """Baixa vídeo com yt-dlp e habilita o solver JS EJS oficial do GitHub."""
    destino.mkdir(parents=True, exist_ok=True)
    executavel = shutil.which("yt-dlp")
    if not executavel:
        raise ErroEtapa3("yt-dlp não encontrado. Instale-o ou forneça um arquivo local.")
    try:
        subprocess.run([
            executavel, "--remote-components", "ejs:github",
            "-f", "best[height<=720]/best",
            "-o", str(destino / "%(id)s.%(ext)s"), url,
        ], check=True)
    except subprocess.CalledProcessError as erro:
        raise ErroEtapa3(
            "O yt-dlp não conseguiu baixar o vídeo. Atualize-o com `python -m pip install -U yt-dlp` "
            "e confirme que o Deno está instalado e disponível no PATH."
        ) from erro
    encontrados = [p for p in destino.iterdir() if p.is_file()]
    if not encontrados:
        raise ErroEtapa3("O vídeo foi solicitado, mas nenhum arquivo foi gravado.")
    return max(encontrados, key=lambda p: p.stat().st_mtime)


def segmentar_texto(texto: str, segundos_por_segmento: float = 30.0) -> list[dict]:
    """Fallback mínimo para testes: divide texto em segmentos sintéticos."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?])\s+", texto) if p.strip()]
    if not partes:
        return []
    return [{"inicio": i * segundos_por_segmento,
             "fim": (i + 1) * segundos_por_segmento,
             "texto": parte} for i, parte in enumerate(partes)]


def analisar_sentimentos_segmentos(df: pd.DataFrame) -> pd.DataFrame:
    """Classifica segmentos com o léxico existente, sem carregar outro modelo grande."""
    resultado = df.copy()
    if resultado.empty:
        resultado["sentimento"] = pd.Series(dtype="object")
        resultado["score"] = pd.Series(dtype="float64")
        return resultado
    from src.modelagem.sentimentos import AnalisadorSentimento
    dados = resultado[["texto"]].rename(columns={"texto": "texto"}).copy()
    dados["comentario_id"] = [f"segmento-{i}" for i in range(len(dados))]
    dados = dados[dados["texto"].str.strip() != ""].copy()
    dados = AnalisadorSentimento(True).aplicar(dados, "texto")
    mapa = dict(zip(dados["comentario_id"], dados[["sentimento", "score"]].itertuples(index=False, name=None)))
    ids = [f"segmento-{i}" for i in range(len(resultado))]
    resultado["sentimento"] = [mapa.get(i, ("indefinido", 0.0))[0] for i in ids]
    resultado["score"] = [mapa.get(i, ("indefinido", 0.0))[1] for i in ids]
    return resultado


def executar_etapa3(
    caminho_midia: Path,
    *,
    video_id: str,
    nome_video: str,
    transcritor: Transcritor,
    pasta_saida: Path,
    idioma: str | None = None,
) -> pd.DataFrame:
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho_midia = Path(caminho_midia)
    audio = pasta_saida / f"{video_id}.wav"
    extrair_audio(caminho_midia, audio)
    segmentos = transcritor.transcrever(audio, idioma)
    linhas = []
    for numero, segmento in enumerate(segmentos, start=1):
        linhas.append({
            "video_id": video_id,
            "nome_video": nome_video,
            "segmento": numero,
            "inicio_segundos": segmento["inicio"],
            "fim_segundos": segmento["fim"],
            "texto": segmento["texto"],
        })
    resultado = pd.DataFrame(linhas)
    if resultado.empty:
        resultado = pd.DataFrame(columns=[
            "video_id", "nome_video", "segmento", "inicio_segundos", "fim_segundos", "texto"
        ])
    resultado = analisar_sentimentos_segmentos(resultado)
    destino = pasta_saida / f"{video_id}_segmentos.csv"
    resultado.to_csv(destino, index=False, encoding="utf-8-sig")
    manifest = {
        "video_id": video_id,
        "nome_video": nome_video,
        "arquivo_audio": str(audio),
        "arquivo_segmentos": str(destino),
        "segmentos": len(resultado),
        "idioma": idioma,
    }
    (pasta_saida / f"{video_id}_manifesto.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return resultado


def ler_videos_selecionados(caminho_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(caminho_csv, encoding="utf-8-sig")
    if not {"nome_video", "link_video"}.issubset(df.columns):
        raise ValueError("CSV precisa das colunas nome_video e link_video")
    df["video_id"] = df["link_video"].apply(extrair_id_video)
    return df
