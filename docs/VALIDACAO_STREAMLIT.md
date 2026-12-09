# Validação da interface — MDNE-UI-01

Base: `25b3606` na branch `integration/etapas2-3-streamlit`. Interface Streamlit com navegação comum, estilos compartilhados e visualizações das três etapas. Nenhum pipeline ou dado foi alterado.

## Verificações

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -p test_streamlit.py -v
```

Quatro testes passaram com diretórios e dados temporários: navegação entre as três páginas sem arquivos; clusters com IDs fora de ordem, comentário sem vetor, embeddings e filtro vazio; etapa 3 com transcrição vazia, imagem ausente e CSV visual inválido; resultado legado e filtro vazio. Verificou-se também a prioridade do manifesto atual sobre o legado.

AppTest executado separadamente para cada página com os dados existentes: nenhuma exceção. A amostra atual foi selecionada por padrão e exibiu oito segmentos e quatro quadros. A revisão de Gabriel corrigiu tipografia, contraste de captions e alertas, eixos dos gráficos e cores por sentimento. A opacidade padrão das captions também foi removida para manter o contraste da cor definida.

Ajuste de navegação: removidos o shim `pages/2_Etapa_2.py` e o diretório vazio `pages`, cuja existência ativava a detecção legada do Streamlit. AppTest usa agora o `main.py` real e verifica a sequência 1 → 2 → 3 → 1, sem exceções nem mensagem `page_not_found`. Duas execuções independentes simulam a entrada direta com `page_name` em `Etapa_2` e `Etapa_3` e verificam a mensagem e o conteúdo da página.

Gabriel reiniciou o servidor e confirmou no Maestri Portal as entradas diretas em `/Etapa_3` e `/Etapa_2`, a sequência 1 → 2 → 3 → 1 e as três páginas em larguras de 1440 e 390 pixels: conteúdo esperado presente, nenhum diálogo de página ausente e nenhuma rolagem horizontal no documento. Inspecionou o carregamento da amostra, dos quadros e dos clusters; capturas foram guardadas localmente, fora do Git. Os testes de filtros e arquivos ausentes/parciais são os AppTests acima. Não foi realizada auditoria completa de acessibilidade.

Suíte completa após o ajuste de navegação: **58 testes e 21 subtestes aprovados**, com Python 3.11.18, Streamlit 1.68.0, ambiente offline para modelos e uma thread. A alteração posterior de opacidade foi conferida por estilo computado e capturas no navegador.

Os tempos são relativos ao arquivo processado; medidas visuais não são reconhecimento semântico. Resultados legados não comprovam modelo ou método. Sem execução de modelos nem novos processamentos nesta validação.

Revisão pontual das cores: o gráfico de sentimentos da Etapa 3 usa mapa compartilhado com a Etapa 1 e o mapa semântico da Etapa 2. Inspeção do gráfico real legado via AppTest confirmou neutro `#f15a24`, negativo `#e9cbd1` e positivo `#157750`, independentemente da ordem das contagens; ausência de classificação tem cor explícita `#b9a6c8`. A distribuição de clusters é apresentada em tabela, sem cores de sentimento.

## Mapa de clusters — MDNE-MAP-E2

Base `8affe97`: o mapa da aba Clusters reutiliza a PCA calculada antes dos filtros, associa os grupos por ID e exclui vetores não finitos ou nulos. A paleta usa todos os IDs de cluster antes dos filtros; para mais de 12 grupos, as cores se repetem. Os clusters são ajustados no espaço original, e não na projeção.

Nove testes de interface passaram com `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1` usando `.venv/bin/python -m unittest discover -s tests -p test_streamlit.py -q`. Incluem IDs fora de ordem, rótulos e cores, coordenadas sob filtro, vetores ausentes e inválidos, filtro vazio e limite de 200 de 205 pontos. AppTest com dados reais exibiu oito cores e 1.200 de 1.958 pontos, sem exceções. Inspeção visual no navegador não foi realizada.
