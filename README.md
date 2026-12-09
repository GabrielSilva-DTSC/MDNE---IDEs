# MDNE — Qual a Melhor IDE?

Projeto acadêmico demonstrativo de análise de dados não estruturados sobre IDEs, a partir de comentários públicos e de áudio/vídeo do YouTube. O projeto reúne três etapas num painel Streamlit:

| Etapa | Processamento | Painel |
|---|---|---|
| 1 | Limpeza, menções a IDEs e análise de sentimentos | Comparação de IDEs e comentários |
| 2 | Análise linguística, sentimentos, embeddings e **clusterização por conteúdo após o sentimento** | Mapa semântico, clusters, exemplos e distribuição de sentimentos |
| 3 | Extração de áudio, transcrição com timestamps, sentimento por segmento e amostragem visual | Áudio, transcrição, quadros e medidas visuais |

Os pipelines gravam arquivos locais; o painel lê essas saídas. Abrir o painel não executa coleta nem transcrição. A busca semântica carrega o modelo de embeddings apenas quando consultada.

## Ambiente e dependências

Ambiente validado: **Python 3.11.18**, Streamlit 1.68.0 e PyTorch para CPU. Para preparar um ambiente Python 3.11:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-etapa2.txt -r requirements-etapa3.txt
python -m pip install pytest
```

`requirements-etapa2.txt` inclui `requirements.txt`, scikit-learn e as dependências de modelos de texto. `requirements-etapa3.txt` acrescenta Whisper, yt-dlp, ffmpeg-python e Pillow. **FFmpeg e ffprobe são executáveis do sistema**: instalar o pacote Python não os instala. Confira:

```bash
ffmpeg -version
ffprobe -version
```

Para executar novamente o processamento linguístico das Etapas 1 e 2:

```bash
python -m spacy download pt_core_news_sm
```

Whisper, pysentimiento, Sentence Transformers e o classificador adicional precisam de pesos em cache ou de acesso à rede no primeiro uso. Para apenas explorar os resultados versionados, não é necessário baixar esses pesos. A reprodução byte a byte dos clusters foi verificada nas versões de bibliotecas registradas em [docs/VALIDACAO_ETAPA2.md](docs/VALIDACAO_ETAPA2.md); versões diferentes podem mudar os grupos.

## Coleta e Etapa 1

A coleta usa a biblioteca padrão e a YouTube Data API v3. Configure `YOUTUBE_API_KEY` no ambiente ou num arquivo `.env` ignorado pelo Git. Não publique a chave.

```bash
python dados/brutos/bronze.py --limite 20
python etapa1.py
```

O coletor aceita seleção de vídeos, limite de registros, inclusão de respostas e orçamento de requisições; consulte `python dados/brutos/bronze.py --help`. Cada execução grava JSON, CSV e manifesto em `dados/brutos/youtube/<execucao>/`. A consolidação utiliza a coleta mais recente com comentários de cada vídeo. Os dados de referência desta entrega estão em `dados/brutos/youtube/20261012T224559_338619Z/`.

A Etapa 1 produz `dados/processados/comentarios_sentimento.csv` e `mencoes_ides.csv`. As análises descrevem a amostra coletada; não constituem um ranking representativo de todos os desenvolvedores.

Na coleta de referência, os 21 vídeos selecionados foram percorridos em 12/10/2026 UTC, com `ordem=time`, limite local zero e `encerramento=api_esgotada` nos JSONs de cada vídeo. Isso descreve a cobertura disponível pela API naquela execução. O painel lê os manifestos associados aos dados e informa quando a cobertura não pode ser verificada.

O comparativo de sentimento é **descritivo**: cada saldo vem acompanhado do número de menções e vídeos, com aviso para um único vídeo. A tabela também apresenta a proporção positiva por menção e a média das proporções nos vídeos em que a IDE aparece, com peso igual por vídeo. A mudança de ordem entre essas medidas não estabelece superioridade. Não se usa sobreposição de intervalos como teste de diferença. Windsurf, por exemplo, tem oito positivas em 12 menções de um vídeo na base versionada.

A reexecução sempre substitui o CSV de menções, inclusive com zero linhas e cabeçalhos completos. Tabelas e figuras específicas de IDE de execuções anteriores são invalidadas; o painel mostra zero menções. A figura legada de intervalos por IDE deixou de ser gerada. Os critérios e regressões estão em [docs/VALIDACAO_ISSUE4.md](docs/VALIDACAO_ISSUE4.md); a checagem em R da [auditoria #4](https://github.com/GabrielSilva-DTSC/MDNE---IDEs/issues/4) é evidência da revisão, sem adicionar inferência à entrega.

## Etapa 2 — sentimentos e clusters

O código de `etapa2.py` e `src/pipeline_etapa2.py` da feature de análise semântica já estava incorporado à main e foi reaproveitado. Para gerar novamente os resultados linguísticos, os sentimentos e os vetores:

```bash
python etapa2.py --embeddings
# Opcional: inclui o segundo classificador para comparação.
python etapa2.py --embeddings --transformer
```

Para **reutilizar o CSV de sentimento e o NPZ já disponíveis**, sem baixar ou executar modelos, comece diretamente no agrupamento:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python -m src.modelagem.clusterizacao --clusters 8 --seed 42
python scripts/validar_clusterizacao.py
```

O agrupamento usa somente embeddings de conteúdo normalizados, com K-means, dez inicializações e seed fixa. O sentimento acompanha a saída para descrever a distribuição de cada grupo. Os vetores são associados por `comentario_id`, independentemente da ordem das linhas; IDs vazios ou duplicados são rejeitados. Comentários sem vetor ou com vetor inválido mantêm `cluster_id` vazio e recebem `status_cluster` explícito. O CSV de entrada precisa conter os seis campos de sentimento, inclusive quando algumas linhas não foram classificadas.

Saídas: `comentarios_cluster.csv` contém `comentario_id`, `cluster_id`, `status_cluster`, os campos `sentimento`, `p_pos`, `p_neu`, `p_neg`, `score`, `metodo_sentimento` e as demais colunas da Etapa 2. `comentarios_cluster_exemplos.csv` contém até três exemplos próximos a cada centroide, com a distância registrada. As opções `--csv`, `--npz` e `--saida` permitem outras entradas e destinos.

Resultado validado em toda a base: **1.958 comentários, oito grupos**, com tamanhos de 284, 179, 224, 288, 271, 157, 382 e 173 para IDs de cluster 0 a 7. Todos os IDs encontraram vetor válido. Foram reaproveitadas 1.942 classificações registradas como `pysentimiento` (996 neutras, 701 positivas e 245 negativas); os outros 16 comentários permanecem sem sentimento. A auditoria conferiu IDs, textos, vídeos e execuções contra as coletas, preservação dos campos de sentimento e reprodução dos dois CSVs por SHA-256.

Na aba **Clusters** da Etapa 2, um gráfico de dispersão mostra a projeção PCA dos embeddings, colorida por cluster. A legenda permite explorar os grupos; ao passar o mouse, aparecem comentário, ID, sentimento e vídeo disponível. A projeção é calculada no corpus completo antes dos filtros, mantendo coordenadas e cores estáveis ao filtrar. O limite de pontos é ajustável, e o painel informa quantos foram exibidos. A PCA apenas aproxima em duas dimensões os agrupamentos ajustados no espaço original.

Metodologia, comandos, exemplos, distribuição por grupo e limites de proveniência: [docs/VALIDACAO_ETAPA2.md](docs/VALIDACAO_ETAPA2.md). Detalhes do processamento linguístico: [docs/ETAPA2.md](docs/ETAPA2.md).

## Etapa 3 — áudio e vídeo em CPU

Há uma amostra real de 20 segundos, recortada entre 20 e 40 segundos do MP4 de referência. Para processá-la integralmente em CPU:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python etapa3.py \
  --arquivo-video dados/processados/etapa3/80dsWdiatrQ_amostra20s.mp4 \
  --video-id amostra_local --nome-video 'Amostra 20s' \
  --modelo base --device cpu
```

Para outra mídia, troque `--arquivo-video`. `--saida` altera a pasta de saída; o painel consulta a pasta padrão `dados/processados/etapa3/`. `--url-video URL` solicita download por yt-dlp; esse caminho depende de rede e da configuração do yt-dlp/runtime JavaScript e não foi validado com download novo nesta entrega.

O pipeline extrai WAV PCM de 16 kHz, mono, 16 bits; o Whisper roda com CPU e `fp16=False`. O adaptador limita os segmentos à duração do áudio. Transcritores externos com timestamps negativos, invertidos, não finitos ou além da duração são rejeitados. Cada segmento recebe sentimento, probabilidades, score e método efetivamente usado. Uma falha no carregamento do pysentimiento é registrada no log e identifica `lexico_reserva` na saída; `--sem-modelo-sentimento` solicita essa alternativa explicitamente, sem equivalência à análise pelo modelo.

A análise visual amostra até 12 quadros a cada cinco segundos, usando o fluxo de vídeo e omitindo com aviso instantes sem imagem. Registra timestamp solicitado, dimensões, médias RGB, brilho e SHA-256. Áudio puro tem estado `sem_video`; ausência de quadros tem estado `sem_quadros`. Reexecuções substituem os quadros gerados sem reaproveitar imagens de outra mídia.

O teste real completo com **Whisper base em CPU e pysentimiento** produziu oito segmentos neutros e quatro quadros 640×360 em 0, 5, 10 e 15 segundos. O WAV mediu 20,015625 s. A revisão independente conferiu timestamps, formato de áudio, caminhos, hashes e cores. Esses tempos se referem à amostra, não ao início do vídeo original.

| Saída em `dados/processados/etapa3/` | Conteúdo |
|---|---|
| `<id>.wav` | Áudio extraído |
| `<id>_segmentos.csv` | Texto, início/fim e seis campos de sentimento |
| `<id>_quadros.csv` | Timestamps, arquivos relativos e medidas visuais |
| `<id>_quadros/quadro_####.png` | Imagens amostradas |
| `<id>_manifesto.json` | Modelo/dispositivo, métodos, estado visual e caminhos relativos |

Comandos de recorte, testes e observações: [docs/VALIDACAO_ETAPA3.md](docs/VALIDACAO_ETAPA3.md). Contratos e funcionamento: [docs/ETAPA3.md](docs/ETAPA3.md).

### Mapa dos segmentos do vídeo completo — aproximadamente 8min35s

A aba **Mapa semântico / Clusters dos segmentos** da Etapa 3 projeta embeddings do **texto transcrito**, sem análise acústica. Nesta entrega, o mapa foi gerado somente para a versão completa `80dsWdiatrQ`, com 109 segmentos entre 0 e 515,1 segundos; a amostra de 20 segundos não recebeu mapa.

Para reproduzir a geração em CPU, reutilizando a transcrição existente:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python -m src.analise.segmentos_semanticos \
  --entrada dados/processados/etapa3/80dsWdiatrQ_segmentos.csv \
  --clusters 4 --seed 42
```

O comando usa Sentence Transformers (`paraphrase-multilingual-MiniLM-L12-v2`), K-means nos vetores normalizados e PCA no corpus inteiro. Não retranscreve o áudio nem recalcula sentimentos. O resultado contém 109 vetores de 384 dimensões e quatro grupos exploratórios de **17, 21, 13 e 58 segmentos**. Quatro é uma escolha explícita de parâmetro, sem comprovar quatro tópicos naturais; o padrão da CLI é dois grupos.

Novas saídas na pasta `dados/processados/etapa3/`:

- `80dsWdiatrQ_segmentos_embeddings.npz`: IDs `video_id:segmento`, vetores e modelo.
- `80dsWdiatrQ_segmentos_clusters.csv`: campos originais, ID, cluster, estado e coordenadas `pca_1`/`pca_2`.
- `80dsWdiatrQ_segmentos_semantica.json`: origem e SHA-256, modelo, parâmetros e nomes dos artefatos.

O painel prioriza o vídeo completo com mapa válido, permite filtrar sentimentos e clusters e mostra texto e timestamps no hover. Lê coordenadas prontas, sem inferência no carregamento. Confere o hash da origem e associa os pontos por ID; artefatos ausentes, inconsistentes ou desatualizados produzem orientação em vez de um mapa incorreto. A transcrição completa é legada e não registra o modelo de transcrição ou método de sentimento; o novo mapa não elimina essa limitação. Veja [docs/EMBEDDINGS_AUDIO.md](docs/EMBEDDINGS_AUDIO.md).

## Abrir o painel

Na raiz do projeto, com o ambiente ativado:

```bash
streamlit run main.py
```

Abra `http://localhost:8501`. A navegação lateral reúne as três etapas; as rotas são `/`, `/Etapa_2` e `/Etapa_3`. A Etapa 2 apresenta dispersão dos clusters, tamanhos, sentimentos por grupo e exemplos, associados por ID. A Etapa 3 prioriza o vídeo completo com mapa semântico válido e permite consultar áudio, timestamps, probabilidades disponíveis e quadros mesmo quando não há fala. Arquivos ausentes, inválidos e filtros vazios apresentam orientação no painel.

A identidade vinho/laranja e as cores de sentimento são compartilhadas. A navegação legada de `pages/` foi removida para evitar conflitos com `st.navigation`. Para implantação no Streamlit Community Cloud, use **Main file path: `main.py`**; alterar esse campo no serviço é uma configuração de implantação separada.

## Testes e evidências

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  NUMEXPR_NUM_THREADS=1 python -m pytest -q
```

A suíte não baixa modelos nem executa inferência real; testa Etapa 1, associação de IDs, esquema de sentimentos, vetores ausentes/inválidos, extração com FFmpeg em mídia sintética, timestamps, reexecução de quadros e interface. Os testes dos novos mapas incluem estabilidade de cores/coordenadas sob filtros, origem alterada, artefatos inválidos e reprodução dos grupos a partir dos vetores. Na revisão da issue #4, **72 testes e 33 subtestes passaram na suíte completa**, seguidos de **10 regressões direcionadas aprovadas** após o ajuste final para metadados incompletos. FFmpeg/ffprobe e as dependências de teste precisam estar instalados.

A validação real de modelos é separada, usando o comando da amostra acima. O Streamlit também foi conferido no navegador em larguras de 1440 e 390 pixels, com entradas diretas e navegação entre as três etapas. Veja [docs/VALIDACAO_STREAMLIT.md](docs/VALIDACAO_STREAMLIT.md).

## Limitações confirmadas

- Os oito clusters são exploratórios, sem rotulação humana ou medição de qualidade semântica. Seus números podem mudar com dados, parâmetros ou bibliotecas. O NPZ registra IDs e modelo, mas não prova independentemente a geração de cada vetor a partir do texto associado.
- Sentimento e transcrição são estimativas sem avaliação quantitativa por referência humana. O Whisper tiny produziu caracteres sem sentido no final da amostra; base melhorou esse caso, mas ainda apresentou possíveis erros. Erros de transcrição podem afetar o sentimento.
- As medidas visuais descrevem aparência. Não há OCR, reconhecimento de objetos ou interpretação semântica das cenas; a amostragem limitada não garante cobertura integral do vídeo. Os timestamps são instantes solicitados ao FFmpeg, sujeitos à resolução dos quadros.
- A validação de nova transcrição em CPU cobriu a amostra curta. Os arquivos antigos de `80dsWdiatrQ` com 109 segmentos e manifesto Windows foram preservados como legado, sem comprovação de modelo/método; o painel os identifica. A geração de embeddings textuais cobriu os 109 segmentos da versão completa, sem nova transcrição. O MP4 original foi mantido como fonte reproduzível da amostra.
