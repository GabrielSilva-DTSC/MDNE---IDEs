"""Utilitários e pipeline da Etapa 3: áudio, vídeo e transcrição."""
from __future__ import annotations

import json
import hashlib
import logging
import math
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Iterable, Protocol

import pandas as pd

logger = logging.getLogger(__name__)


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
    if not Path(video).is_file():
        raise ErroEtapa3(f"Arquivo de mídia não encontrado: {video}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    _executar([
        "ffmpeg", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
        "-c:a", "pcm_s16le", str(destino),
    ])
    if not destino.exists():
        raise ErroEtapa3("A extração terminou, mas o arquivo de áudio não foi criado.")
    return destino


def _executar(comando):
    try:
        return subprocess.run(comando, check=True, capture_output=True, text=True)
    except FileNotFoundError as erro:
        raise ErroEtapa3(f"Executável não encontrado: {comando[0]}") from erro
    except subprocess.CalledProcessError as erro:
        raise ErroEtapa3(f"Falha em {comando[0]}: {erro.stderr.strip()[-1500:]}") from erro


def _info_midia(caminho):
    if not Path(caminho).is_file():
        raise ErroEtapa3(f"Arquivo de mídia não encontrado: {caminho}")
    saida = _executar(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(caminho)])
    try:
        return json.loads(saida.stdout)
    except (ValueError, TypeError) as erro:
        raise ErroEtapa3("ffprobe retornou dados inválidos") from erro


def _limpar_quadros_gerados(quadros, atuais=()):
    if quadros.is_dir():
        for anterior in quadros.iterdir():
            if re.fullmatch(r"quadro_\d{4}\.png", anterior.name) and anterior.name not in atuais:
                anterior.unlink()


def extrair_quadros(midia, pasta_saida, video_id, intervalo=5.0, max_quadros=12):
    """Extrai quadros em instantes solicitados e descreve suas cores médias RGB."""
    from PIL import Image, ImageStat

    info = _info_midia(midia)
    videos = [s for s in info.get("streams", []) if s.get("codec_type") == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    colunas = ["arquivo", "timestamp_segundos", "largura", "altura", "media_r", "media_g", "media_b", "brilho_medio", "sha256"]
    quadros = pasta_saida / f"{video_id}_quadros"
    if not videos:
        _limpar_quadros_gerados(quadros)
        return pd.DataFrame(columns=colunas), "sem_video"
    try:
        duracao = float(videos[0].get("duration", ""))
    except (ValueError, TypeError):
        try:
            duracao = float(info["format"]["duration"])
        except (KeyError, ValueError, TypeError) as erro:
            raise ErroEtapa3("Duração da mídia indisponível para amostragem visual") from erro
    if not math.isfinite(duracao) or duracao <= 0:
        raise ErroEtapa3("Duração da mídia inválida para amostragem visual")
    quadros.mkdir(parents=True, exist_ok=True)
    linhas = []
    with tempfile.TemporaryDirectory(prefix=f".{video_id}_quadros_", dir=pasta_saida) as temporario:
        staging = Path(temporario)
        for numero in range(min(max_quadros, math.ceil(duracao / intervalo))):
            instante = numero * intervalo
            imagem = staging / f"quadro_{numero:04d}.png"
            _executar(["ffmpeg", "-v", "error", "-y", "-ss", str(instante), "-i", str(midia),
                       "-map", f"0:{videos[0]['index']}", "-frames:v", "1", "-threads", "1", str(imagem)])
            if not imagem.is_file():
                logger.warning("FFmpeg não encontrou quadro em %.3fs; instante omitido", instante)
                continue
            with Image.open(imagem) as original:
                rgb = original.convert("RGB")
                r, g, b = ImageStat.Stat(rgb).mean
                largura, altura = rgb.size
            linhas.append([(quadros / imagem.name).relative_to(pasta_saida).as_posix(), instante, largura, altura,
                           r, g, b, .299*r + .587*g + .114*b, hashlib.sha256(imagem.read_bytes()).hexdigest()])
        atuais = {Path(linha[0]).name for linha in linhas}
        for imagem in staging.iterdir():
            imagem.replace(quadros / imagem.name)
        _limpar_quadros_gerados(quadros, atuais)
    return pd.DataFrame(linhas, columns=colunas), "analisado" if linhas else "sem_quadros"


class WhisperTranscritor:
    """Adaptador opcional; o pacote openai-whisper é carregado sob demanda."""

    def __init__(self, modelo: str = "tiny", device: str = "cpu"):
        self.modelo_nome = modelo
        self.device = device
        self.modelo = None

    def transcrever(self, caminho: Path, idioma: str | None = None) -> list[dict]:
        try:
            import whisper
        except ImportError as erro:
            raise ErroEtapa3(
                "Whisper não está instalado. Execute `python -m pip install openai-whisper`."
            ) from erro
        if self.modelo is None:
            self.modelo = whisper.load_model(self.modelo_nome, device=self.device)
        opcoes = {"task": "transcribe", "verbose": False, "fp16": False}
        if idioma:
            opcoes["language"] = idioma
        resultado = self.modelo.transcribe(str(caminho), **opcoes)
        segmentos = []
        with wave.open(str(caminho), "rb") as wav:
            duracao = wav.getnframes() / wav.getframerate()
        for item in resultado.get("segments", []):
            texto = str(item.get("text", "")).strip()
            inicio, fim = float(item.get("start", 0.0)), float(item.get("end", 0.0))
            if texto and inicio < duracao:
                segmentos.append({
                    "inicio": inicio,
                    "fim": min(fim, duracao),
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
        resultado = subprocess.run([
            executavel, "--remote-components", "ejs:github",
            "--no-playlist", "--print", "after_move:filepath",
            "-f", "best[height<=720]/best",
            "-o", str(destino / "%(id)s.%(ext)s"), url,
        ], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as erro:
        raise ErroEtapa3(
            "O yt-dlp não conseguiu baixar o vídeo. Atualize-o com `python -m pip install -U yt-dlp` "
            "e confirme que o Deno está instalado e disponível no PATH."
        ) from erro
    linhas = resultado.stdout.strip().splitlines()
    if len(linhas) != 1:
        raise ErroEtapa3("yt-dlp não informou exatamente um arquivo final")
    caminho = Path(linhas[0]).resolve()
    if not caminho.is_relative_to(destino.resolve()) or not caminho.is_file():
        raise ErroEtapa3("yt-dlp informou arquivo inexistente ou fora do diretório de destino")
    return caminho


def segmentar_texto(texto: str, segundos_por_segmento: float = 30.0) -> list[dict]:
    """Fallback mínimo para testes: divide texto em segmentos sintéticos."""
    partes = [p.strip() for p in re.split(r"(?<=[.!?])\s+", texto) if p.strip()]
    if not partes:
        return []
    return [{"inicio": i * segundos_por_segmento,
             "fim": (i + 1) * segundos_por_segmento,
             "texto": parte} for i, parte in enumerate(partes)]


def analisar_sentimentos_segmentos(df: pd.DataFrame, usar_modelo: bool = True) -> pd.DataFrame:
    """Preserva as probabilidades e o método efetivamente usado pelo analisador."""
    resultado = df.copy()
    campos = ["sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"]
    if resultado.empty:
        for campo in campos:
            resultado[campo] = pd.Series(dtype="object" if campo in ("sentimento", "metodo_sentimento") else "float64")
        return resultado
    from src.modelagem.sentimentos import AnalisadorSentimento
    dados = AnalisadorSentimento(usar_modelo).aplicar(resultado[["texto"]].copy(), "texto")
    for campo in campos:
        resultado[campo] = dados[campo]
    return resultado


def executar_etapa3(
    caminho_midia: Path,
    *,
    video_id: str,
    nome_video: str,
    transcritor: Transcritor,
    pasta_saida: Path,
    idioma: str | None = None,
    usar_modelo_sentimento: bool = True,
) -> pd.DataFrame:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", video_id) or len(video_id) > 100:
        raise ValueError("video_id deve conter apenas letras, números, hífen e sublinhado")
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho_midia = Path(caminho_midia)
    audio = pasta_saida / f"{video_id}.wav"
    extrair_audio(caminho_midia, audio)
    with wave.open(str(audio), "rb") as wav:
        duracao_audio = wav.getnframes() / wav.getframerate()
    segmentos = transcritor.transcrever(audio, idioma)
    linhas = []
    for numero, segmento in enumerate(segmentos, start=1):
        try:
            inicio, fim = float(segmento["inicio"]), float(segmento["fim"])
        except (KeyError, TypeError, ValueError) as erro:
            raise ErroEtapa3(f"Timestamps inválidos no segmento {numero}") from erro
        if not (math.isfinite(inicio) and math.isfinite(fim) and 0 <= inicio < fim <= duracao_audio):
            raise ErroEtapa3(f"Timestamps fora da duração do áudio no segmento {numero}")
        linhas.append({
            "video_id": video_id,
            "nome_video": nome_video,
            "segmento": numero,
            "inicio_segundos": inicio,
            "fim_segundos": fim,
            "texto": segmento["texto"],
        })
    resultado = pd.DataFrame(linhas)
    if resultado.empty:
        resultado = pd.DataFrame(columns=[
            "video_id", "nome_video", "segmento", "inicio_segundos", "fim_segundos", "texto"
        ])
    resultado = analisar_sentimentos_segmentos(resultado, usar_modelo_sentimento)
    destino = pasta_saida / f"{video_id}_segmentos.csv"
    resultado.to_csv(destino, index=False, encoding="utf-8-sig")
    quadros, estado_visual = extrair_quadros(caminho_midia, pasta_saida, video_id)
    arquivo_quadros = pasta_saida / f"{video_id}_quadros.csv"
    quadros.to_csv(arquivo_quadros, index=False, encoding="utf-8-sig")
    manifest = {
        "video_id": video_id,
        "nome_video": nome_video,
        "arquivo_audio": audio.name,
        "arquivo_segmentos": destino.name,
        "segmentos": len(resultado),
        "idioma": idioma,
        "transcricao": {"modelo": getattr(transcritor, "modelo_nome", "externo"), "device": getattr(transcritor, "device", None)},
        "metodos_sentimento": sorted(resultado["metodo_sentimento"].dropna().unique().tolist()),
        "visual": {"estado": estado_visual, "arquivo_quadros": arquivo_quadros.name,
                   "metodo": "quadros disponíveis do fluxo de vídeo a cada 5s, máximo 12; médias RGB e brilho ponderado",
                   "limitacoes": "Timestamps solicitados ao ffmpeg; sem OCR ou reconhecimento semântico."},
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
