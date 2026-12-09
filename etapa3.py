"""Executa a Etapa 3 sobre arquivos locais ou links dos vídeos selecionados.

Exemplos:
    python etapa3.py --arquivo-video VIDEO.mp4 --nome-video "Meu vídeo" --modelo small
    python etapa3.py --arquivo-videos dados/brutos/videos.csv --max-videos 3
"""
import argparse
import logging
from pathlib import Path

from src.comum import garantir_pastas
from src.etapa3_audio_video import (
    WhisperTranscritor,
    baixar_video,
    executar_etapa3,
    ler_videos_selecionados,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("etapa3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivo-video", type=Path, help="Vídeo ou áudio local")
    parser.add_argument("--url-video", help="URL do vídeo (requer yt-dlp)")
    parser.add_argument("--video-id", help="ID curto para nomear os arquivos")
    parser.add_argument("--nome-video", default="Vídeo selecionado")
    parser.add_argument("--arquivo-videos", type=Path, default=Path("dados/brutos/videos.csv"))
    parser.add_argument("--max-videos", type=int, default=0, help="0 = todos")
    parser.add_argument("--modelo", default="tiny", help="Modelo Whisper: tiny, base, small, medium ou large")
    parser.add_argument("--device", choices=["cpu"], default="cpu", help="Dispositivo de inferência (CPU)")
    parser.add_argument("--sem-modelo-sentimento", action="store_true", help="Usa o léxico de reserva explicitamente")
    parser.add_argument("--idioma", default="pt", help="Código de idioma; use '' para autodetectar")
    parser.add_argument("--saida", type=Path, default=Path("dados/processados/etapa3"))
    args = parser.parse_args()

    garantir_pastas()
    transcritor = WhisperTranscritor(args.modelo, device=args.device)
    idioma = args.idioma.strip() or None

    if args.arquivo_video or args.url_video:
        media = args.arquivo_video
        if args.url_video:
            media = baixar_video(args.url_video, args.saida / "downloads")
        if media is None:
            parser.error("Informe --arquivo-video ou --url-video")
        video_id = args.video_id or media.stem
        executar_etapa3(media, video_id=video_id, nome_video=args.nome_video,
                        transcritor=transcritor, pasta_saida=args.saida, idioma=idioma,
                        usar_modelo_sentimento=not args.sem_modelo_sentimento)
        logger.info("Etapa 3 concluída para %s", args.nome_video)
        return

    selecionados = ler_videos_selecionados(args.arquivo_videos)
    if args.max_videos:
        selecionados = selecionados.head(args.max_videos)
    if selecionados.empty:
        raise ValueError("Nenhum vídeo encontrado no CSV")
    logger.info("Use %d vídeos do CSV. Baixe/forneça os arquivos locais manualmente:", len(selecionados))
    for _, linha in selecionados.iterrows():
        logger.info("%s | %s | %s", linha["video_id"], linha["nome_video"], linha["link_video"])


if __name__ == "__main__":
    main()
