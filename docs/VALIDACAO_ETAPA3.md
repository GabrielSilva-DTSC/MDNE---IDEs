# Validação da Etapa 3 — MDNE-E3-01

Amostra real: `dados/processados/etapa3/80dsWdiatrQ_amostra20s.mp4`, 20 segundos recortados entre 20 e 40 segundos do arquivo `downloads/80dsWdiatrQ.mp4` (vídeo original com cerca de 515 segundos). O vídeo completo não foi transcrito. Comandos executados na raiz:

```bash
ffmpeg -v error -y -ss 20 -i dados/processados/etapa3/downloads/80dsWdiatrQ.mp4 -t 20 -map 0:v:0 -map 0:a:0 -c:v libx264 -threads 1 -preset ultrafast -c:a aac dados/processados/etapa3/80dsWdiatrQ_amostra20s.mp4
PATH="$PWD/.venv/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python -m unittest discover -s tests -p test_etapa3.py -v
PATH="$PWD/.venv/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python etapa3.py --arquivo-video dados/processados/etapa3/80dsWdiatrQ_amostra20s.mp4 --video-id 80dsWdiatrQ_amostra20s --nome-video 'Amostra 20s' --modelo tiny --device cpu
```

Os 9 testes direcionados passaram, incluindo FFmpeg em vídeo e áudio sintéticos, áudio sem vídeo, transcrição simulada e vazia, esquema de sentimento, timestamps e caminhos inválidos, escolha de download e configuração CPU/FP32. Tiny foi executado ponta a ponta offline com `pysentimiento` real. O WAV tem 16.000 Hz, um canal, 16 bits e duração 20,015625 s. Foram extraídos quatro quadros 640×360 nos instantes solicitados 0, 5, 10 e 15 s. A verificação dos hashes das quatro imagens passou; o quadro 3 foi inspecionado e mostra uma tier list de IDEs. Isso não transforma as estatísticas de cor em análise semântica.

Foi observado um erro concreto na transcrição tiny: o trecho final continha caracteres CJK sem sentido. O timestamp válido não comprova a precisão da transcrição. Foi feita **uma** comparação na mesma amostra, usando `WhisperTranscritor('base', device='cpu').transcrever(Path('dados/processados/etapa3/80dsWdiatrQ_amostra20s.wav'), 'pt')`, nas mesmas variáveis de ambiente. Base eliminou os caracteres CJK no trecho final e produziu uma frase mais legível, ainda com possíveis erros (por exemplo, “DS” e “Os Able”). Não há transcrição de referência humana nem avaliação quantitativa de precisão.

As saídas verificáveis `80dsWdiatrQ_amostra20s_segmentos.csv`, `_quadros.csv`, `_quadros/`, `.wav` e `_manifesto.json` utilizam a transcrição base da comparação, reaproveitada temporariamente em `/tmp/mdne_e3_base_segmentos.json` por um adaptador com `modelo_nome='base'` e `device='cpu'`; a etapa seguinte executou o analisador real e o pipeline visual. Resultado: 8 segmentos, todos classificados como neutros pelo `pysentimiento`, com as probabilidades e o método registrados. Os segmentos e avaliações de sentimento dependem de reconhecimento automático sujeito a erros. O último término foi limitado ao fim do WAV. Para repetir integralmente, use o comando acima trocando `--modelo tiny` por `--modelo base`; resultados de modelos podem variar.

Os arquivos legados `80dsWdiatrQ.wav`, `80dsWdiatrQ_segmentos.csv` e `80dsWdiatrQ_manifesto.json` são da entrega anterior: 109 segmentos, manifesto com caminhos Windows e sem registro verificável de modelo ou método de sentimento. Não são evidência desta validação. O MP4 original continua sendo a fonte da amostra.
