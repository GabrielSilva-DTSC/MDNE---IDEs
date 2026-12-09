# Etapa 3 — áudio e inspeção visual simples

Com as dependências de `requirements.txt` e `requirements-etapa3.txt` instaladas, FFmpeg e ffprobe no PATH, execute:

```bash
python etapa3.py --arquivo-video caminho/video.mp4 --video-id exemplo --modelo tiny --device cpu
```

O Whisper usa CPU e `fp16=False`; `--modelo base` é alternativa maior. Modelos Whisper e pysentimiento precisam estar em cache ou ser baixados. O áudio é extraído para WAV mono PCM de 16 kHz. Para cada trecho transcrito, o CSV contém início, fim, texto, `sentimento`, `p_pos`, `p_neu`, `p_neg`, `score` e `metodo_sentimento`. Se o carregamento do pysentimiento falhar, o analisador existente informa o motivo no log e marca `lexico_reserva`; `--sem-modelo-sentimento` solicita explicitamente esse fallback. Um CSV sem segmentos preserva as colunas. O adaptador Whisper limita o fim dos segmentos à duração real do WAV e descarta segmentos que começam após o áudio; timestamps inválidos dos transcritores são rejeitados.

O pipeline extrai até 12 quadros nos instantes solicitados de 0, 5, 10 segundos etc., com dimensões, médias RGB, brilho ponderado e SHA-256 no CSV visual. Usa a duração do fluxo de vídeo selecionado; quando ela não está disponível usa a duração do contêiner. Cada execução extrai em uma pasta temporária nova; instantes sem quadro são omitidos com aviso e quadros antigos não são publicados. O manifesto indica `analisado`, `sem_video` para áudio puro ou `sem_quadros` se nenhum quadro foi encontrado. Os caminhos no manifesto e no CSV de quadros são relativos à pasta de saída, inclusive quando o projeto é movido. O ID de saída aceita somente letras ASCII, números, hífen e sublinhado. A opção `--url-video` usa o caminho final informado pelo yt-dlp, dentro da pasta de downloads, sem selecionar outro arquivo por data.

As medidas visuais descrevem aparência; não incluem OCR, detecção de objetos, reconhecimento semântico ou interpretação da tela. Os timestamps visuais são instantes solicitados ao FFmpeg, sujeitos à resolução dos quadros. Whisper e sentimento são estimativas e podem errar; consulte [VALIDACAO_ETAPA3.md](VALIDACAO_ETAPA3.md) para o teste real e as limitações observadas.
