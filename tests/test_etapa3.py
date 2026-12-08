# Testes da Etapa 3 sem vídeo real, rede ou download de modelos.
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.etapa3_audio_video import extrair_id_video, segmentar_texto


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


if __name__ == "__main__":
    unittest.main()
