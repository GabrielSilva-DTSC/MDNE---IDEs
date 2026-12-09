# Validação da clusterização por conteúdo — MDNE-E2-01

Base: CSV e NPZ existentes da Etapa 2, 1.958 comentários, sem amostragem. Executado com Python 3.11.18, numpy 2.4.6, pandas 3.1.2 e scikit-learn 1.9.1; threads limitadas a uma. Os comandos partem da raiz do repositório:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -p test_clusterizacao.py -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m src.modelagem.clusterizacao
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/validar_clusterizacao.py
```

O comando de clusterização lê `comentarios_etapa2.csv` e `comentarios_etapa2_embeddings.npz`, gravando `comentarios_cluster.csv` e `comentarios_cluster_exemplos.csv`. Aceita `--csv`, `--npz`, `--saida`, `--clusters` e `--seed`. As linhas são associadas por ID, ordenadas por ID antes do ajuste, vetores válidos normalizados em L2, e agrupadas com K-means (8 grupos, seed 42, 10 inicializações). A entrada do modelo contém somente embeddings; sentimento acompanha o CSV para descrição. IDs vazios ou repetidos são erro; vetores sem correspondência ou com valores não finitos/norma zero recebem respectivamente `embedding_ausente` ou `embedding_invalido` e `cluster_id` vazio. IDs extras no NPZ são ignorados. Não há ajuste quando não existem vetores válidos distintos suficientes. Exemplos são os três comentários mais próximos de cada centroide em distância euclidiana no espaço normalizado.

Na execução registrada todos os 1.958 comentários foram agrupados: grupos 0 a 7 com 284, 179, 224, 288, 271, 157, 382 e 173 comentários. Exemplos: grupo 1 `UgyX8Fei9DRtddbj8K54AaABAg` menciona Eclipse e Java; grupo 6 `Ugx8ZK4t01CvcHJlQxF4AaABAg` diz que utiliza VSCode; grupo 7 `UgymI8qp1wVo6xNCvvh4AaABAg` agradece. O arquivo de exemplos registra os textos e distâncias completos. Uma segunda execução no mesmo ambiente gerou arquivos idênticos por SHA-256: CSV principal `dc484f3599f6e1c8c71803485705de18e4ce9a49878faa05741b8167cdc6539e`; exemplos `9d96fd39b2c4a6c302c5cb69b38102b1891edbdc244e1bd7e1c76d9c4330fce3`.

A auditoria cruzou por ID, com validação um-para-um, a Etapa 2 e as coletas JSON consolidadas por `carregar_coletas`: 1.958 correspondências, nenhum ID faltante ou duplicado, zero diferenças de vídeo ou execução. Sete textos diferem apenas por CRLF versus LF; após normalização não há diferença de texto. O CSV de clusters preserva exatamente os seis campos de sentimento da Etapa 2 por ID. Neste CSV, 1.942 linhas identificam `pysentimiento` e 16 não têm método ou sentimento: 996 neutros, 701 positivos e 245 negativos. `src/modelagem/sentimentos.py` identifica o analisador português `pysentimiento` e o fallback `lexico_reserva`; a coluna registra o método usado, mas os arquivos brutos não contêm classificação de sentimento, portanto não comprovam por si só a execução do modelo nem a correção de suas previsões.

| Grupo | Sem sentimento | Negativo | Neutro | Positivo |
|---|---:|---:|---:|---:|
| 0 | 1 | 38 | 158 | 87 |
| 1 | 1 | 18 | 113 | 47 |
| 2 | 7 | 15 | 86 | 116 |
| 3 | 4 | 72 | 149 | 63 |
| 4 | 1 | 47 | 166 | 57 |
| 5 | 0 | 8 | 58 | 91 |
| 6 | 2 | 46 | 244 | 90 |
| 7 | 0 | 1 | 22 | 150 |

Limitações: oito grupos são uma escolha exploratória, sem avaliação de qualidade semântica ou rotulação humana. Proximidade semântica pode refletir tom e conteúdo; sentimento não é entrada explícita. A representatividade é apenas distância ao centroide, não garantia de tema homogêneo. Os IDs numéricos dos grupos não têm significado estável entre alterações de dados, parâmetros ou versões de bibliotecas; a reprodução verificada refere-se ao ambiente acima. O NPZ informa o modelo `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, mas não permite auditar de forma independente que os vetores foram de fato gerados a partir dos textos identificados.
