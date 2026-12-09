# Mapa semântico da transcrição de áudio

O processamento gera embeddings dos textos transcritos dos segmentos; não analisa características acústicas do áudio. A geração é feita no CLI, não durante a renderização do Streamlit. Para a transcrição legada completa de `80dsWdiatrQ` (109 segmentos):

```bash
PATH="$PWD/.venv/bin:$PATH" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python -m src.analise.segmentos_semanticos --entrada dados/processados/etapa3/80dsWdiatrQ_segmentos.csv --clusters 4 --seed 42
```

É necessário ter `sentence-transformers`, scikit-learn e o modelo `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` no ambiente. O modelo é carregado em CPU. `--modelo-embedding` troca o modelo e `--saida` altera o diretório de saída, cujo padrão é o diretório do CSV. A CLI tem padrão de dois grupos; quatro foram escolhidos apenas para a demonstração exploratória da transcrição completa.

O nome de cada arquivo é derivado do nome do CSV de entrada: `_embeddings.npz`, `_clusters.csv` e `_semantica.json`. O NPZ guarda IDs, vetores e modelo; o CSV preserva as colunas originais e acrescenta `segmento_id` (`video_id:segmento`), `cluster_id`, `status_cluster`, `pca_1` e `pca_2`. O JSON guarda o caminho relativo e SHA-256 do CSV de origem, nomes de saída relativos, modelo, parâmetros e estado. IDs ausentes, repetidos ou segmentos não inteiros positivos são rejeitados antes de gerar saída. Texto vazio, embedding ausente ou inválido não entra no ajuste; vetores válidos insuficientes ou sem diversidade suficiente não recebem grupos nem coordenadas. Esses estados ficam explícitos no CSV, e o esquema é mantido mesmo com entrada vazia.

Os segmentos válidos são ordenados por ID antes dos ajustes, vetores L2 normalizados alimentam K-means com seed fixa e PCA de duas dimensões sobre o corpus completo; nenhuma coluna de sentimento entra no modelo. As coordenadas não devem ser recalculadas após filtros da interface. Os IDs dos grupos são discretos e não representam nomes ou temas garantidos. O CSV legado registra sentimento e score, mas não registra probabilidades nem método; eles não são inventados. A transcrição pode conter erros de reconhecimento; grupos, coordenadas e sentimento não foram validados por humanos e devem ser interpretados de forma exploratória.

## Execução validada no vídeo completo

Gabriel executou o comando acima em CPU, com o modelo em cache e rede desabilitada: 109 segmentos, 109 vetores de 384 dimensões e quatro grupos de 17, 21, 13 e 58 segmentos (IDs 0 a 3). Os artefatos foram gravados apenas para `80dsWdiatrQ_segmentos.csv`, que cobre de 0 a 515,1 segundos. Não houve nova transcrição nem geração para a amostra de 20 segundos. A escolha de quatro grupos é um parâmetro exploratório; não comprova quatro tópicos naturais.
