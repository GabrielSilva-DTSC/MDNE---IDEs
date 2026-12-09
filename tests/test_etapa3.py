# Testes da Etapa 3 sem vídeo real, rede ou download de modelos.
import tempfile
import unittest
import json
import subprocess
import wave
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.etapa3_audio_video import (ErroEtapa3, WhisperTranscritor, baixar_video, executar_etapa3,
                                   extrair_audio, extrair_id_video, segmentar_texto)


class FakeTranscritor:
    def __init__(self, segmentos):
        self.segmentos = segmentos

    def transcrever(self, caminho, idioma=None):
        return self.segmentos


class TestEtapa3(unittest.TestCase):
    def test_extrair_id_video(self):
        self.assertEqual(extrair_id_video("qD3zyh7-hpw"), "qD3zyh7-hpw")
        self.assertEqual(extrair_id_video("https://youtu.be/qD3zyh7-hpw"), "qD3zyh7-hpw")
        self.assertEqual(extrair_id_video("https://youtube.com/shorts/mshwmDsZ9js"), "mshwmDsZ9js")

    def test_segmentacao_texto(self):
        segmentos = segmentar_texto("Gostei muito. A IDE ficou lenta!", 30)
        self.assertEqual(len(segmentos), 2)
        self.assertEqual(segmentos[0]["inicio"], 0)
        self.assertEqual(segmentos[1]["texto"], "A IDE ficou lenta!")

    def test_id_video_invalido(self):
        with self.assertRaises(ValueError):
            extrair_id_video("não é um link válido")

    def gerar_midia(self, pasta, video=True):
        caminho = pasta / ("teste.mp4" if video else "teste.wav")
        comando = ["ffmpeg", "-v", "error", "-y"]
        if video:
            comando += ["-f", "lavfi", "-i", "color=c=red:s=64x48:r=5:d=2"]
        comando += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-t", "2", "-threads", "1", str(caminho)]
        subprocess.run(comando, check=True, capture_output=True)
        return caminho

    def test_video_audio_quadros_e_sentimento(self):
        with tempfile.TemporaryDirectory() as temp:
            raiz = Path(temp)
            midia = self.gerar_midia(raiz)
            saida = raiz / "saida"
            df = executar_etapa3(midia, video_id="teste", nome_video="Teste", pasta_saida=saida,
                transcritor=FakeTranscritor([{"inicio": 0, "fim": 1, "texto": "Muito bom"}]),
                usar_modelo_sentimento=False)
            with wave.open(str(saida / "teste.wav"), "rb") as wav:
                self.assertEqual((wav.getframerate(), wav.getnchannels(), wav.getsampwidth()), (16000, 1, 2))
            self.assertEqual(df.loc[0, "metodo_sentimento"], "lexico_reserva")
            self.assertEqual(df.loc[0, "sentimento"], "positivo")
            manifesto = json.loads((saida / "teste_manifesto.json").read_text())
            self.assertEqual(manifesto["visual"]["estado"], "analisado")
            quadros = pd.read_csv(saida / manifesto["visual"]["arquivo_quadros"])
            self.assertEqual((quadros.loc[0, "largura"], quadros.loc[0, "altura"]), (64, 48))
            self.assertGreater(quadros.loc[0, "media_r"], quadros.loc[0, "media_g"])
            self.assertEqual(quadros.loc[0, "timestamp_segundos"], 0)
            self.assertTrue((saida / quadros.loc[0, "arquivo"]).is_file())

    def test_audio_puro_e_esquema_vazio(self):
        with tempfile.TemporaryDirectory() as temp:
            raiz = Path(temp)
            df = executar_etapa3(self.gerar_midia(raiz, False), video_id="audio", nome_video="A",
                                 pasta_saida=raiz / "saida", transcritor=FakeTranscritor([]))
            campos = {"sentimento", "p_pos", "p_neu", "p_neg", "score", "metodo_sentimento"}
            self.assertTrue(campos.issubset(df.columns))
            self.assertTrue(df.empty)
            manifesto = json.loads((raiz / "saida/audio_manifesto.json").read_text())
            self.assertEqual(manifesto["visual"]["estado"], "sem_video")
            self.assertTrue(pd.read_csv(raiz / "saida/audio_quadros.csv").empty)

    def test_timestamps_caminhos_e_erros(self):
        with tempfile.TemporaryDirectory() as temp:
            raiz = Path(temp)
            midia = self.gerar_midia(raiz, False)
            for inicio, fim in [(0, 3), (-1, 1), (1, 1), (float("nan"), 1)]:
                with self.subTest(inicio=inicio, fim=fim), self.assertRaises(ErroEtapa3):
                    executar_etapa3(midia, video_id="x", nome_video="x", pasta_saida=raiz / "out",
                                    transcritor=FakeTranscritor([{"inicio": inicio, "fim": fim, "texto": "x"}]))
            for identificador in ("../fora", "/tmp/fora", "..", "a/b"):
                with self.subTest(id=identificador), self.assertRaises(ValueError):
                    executar_etapa3(midia, video_id=identificador, nome_video="x", pasta_saida=raiz / "out",
                                    transcritor=FakeTranscritor([]))
            with self.assertRaisesRegex(ErroEtapa3, "não encontrado"):
                extrair_audio(raiz / "inexistente.mp4", raiz / "out.wav")
            with patch("src.etapa3_audio_video.shutil.which", return_value=None), self.assertRaisesRegex(ErroEtapa3, "FFmpeg"):
                extrair_audio(midia, raiz / "out.wav")

    def test_whisper_configura_cpu_e_fp32(self):
        with tempfile.TemporaryDirectory() as temp, patch("whisper.load_model") as carregar:
            audio = self.gerar_midia(Path(temp), False)
            carregar.return_value.transcribe.return_value = {"segments": [
                {"start": 1, "end": 2.3, "text": "teste"},
                {"start": 3, "end": 4, "text": "fora"}]}
            segmentos = WhisperTranscritor("tiny", "cpu").transcrever(audio, "pt")
            carregar.assert_called_once_with("tiny", device="cpu")
            self.assertFalse(carregar.return_value.transcribe.call_args.kwargs["fp16"])
            self.assertEqual(segmentos, [{"inicio": 1., "fim": 2., "texto": "teste"}])

    def test_download_rejeita_saida_fora_do_destino(self):
        with tempfile.TemporaryDirectory() as temp:
            raiz = Path(temp)
            externo = raiz / "outro.mp4"
            externo.touch()
            with patch("src.etapa3_audio_video.shutil.which", return_value="yt-dlp"), \
                 patch("src.etapa3_audio_video.subprocess.run") as run:
                run.return_value.stdout = str(externo) + "\n"
                with self.assertRaisesRegex(ErroEtapa3, "fora"):
                    baixar_video("https://example.com", raiz / "downloads")

    def test_download_usa_arquivo_reportado_nao_o_mais_recente(self):
        with tempfile.TemporaryDirectory() as temp:
            pasta = Path(temp)
            certo, antigo = pasta / "correto.mp4", pasta / "outro.mp4"
            certo.touch()
            antigo.touch()
            with patch("src.etapa3_audio_video.shutil.which", return_value="yt-dlp"), \
                 patch("src.etapa3_audio_video.subprocess.run") as run:
                run.return_value.stdout = str(certo) + "\n"
                self.assertEqual(baixar_video("https://example.com", pasta), certo.resolve())


if __name__ == "__main__":
    unittest.main()
