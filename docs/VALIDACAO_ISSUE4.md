# Validação da correção da issue 4

Base: `0ddca23ab51d9b9368907554d55bb86517710a29`. Esta é uma correção dos critérios do parecer de Alessio, não uma nova auditoria. A revisão de todas as alterações cabe a Richard; Gabriel faz a integração.

A Etapa 1 sobrescreve `mencoes_ides.csv` também quando não há menções e invalida as tabelas e figuras IDE conhecidas antes de gerar a nova saída. A figura legada `intervalos_positivos_ide.png` é removida e não é mais gerada. Arquivos alheios à saída gerada são preservados. Sem comentários classificados, o preditor não recebe um lote vazio. Os testes executam a etapa com léxico de reserva e processamento de texto substituído por uma função local, em pastas temporárias; não reprocessam os dados reais.

O painel descreve pares únicos comentário–IDE; um comentário pode contribuir para mais de uma IDE. Os saldos são pontos percentuais de positivos menos negativos, acompanhados de menções e vídeos. A tabela inclui contagens, proporções por menção e média das proporções por vídeo com peso igual, cujo denominador são os vídeos em que a IDE aparece. Um único vídeo é sinalizado. As medidas podem mudar de ordem com a ponderação; isso descreve sensibilidade, não superioridade. `comparar_grupos` fornece apenas contagens, proporções e deltas descritivos, sem decisão por sobreposição de intervalos. Os helpers numéricos anteriores permanecem para compatibilidade; as saídas por IDE não calculam nem exibem intervalos.

O teste lê os CSVs versionados, sem modificá-los, para conferir os valores citados no parecer: VS Code 19,27% por menção e 26,90% na média por vídeo; Vim/Neovim 24,32% e 23,87%; Windsurf 8 positivas em 12 menções de um vídeo. Não há novo contraste ou reamostragem inferencial por IDE. A correção não valida o sentimento nem a representatividade da seleção.

A descrição de fonte usa os pares execução–vídeo presentes no CSV de comentários classificados e confere os manifestos globais e os JSONs desses vídeos. Nos dados versionados encontra 21 vídeos, coleta em 12/10/2026 UTC, `ordem=time`, `limite=0` e `encerramento=api_esgotada`. Outros dados são descritos a partir dos próprios metadados ou ficam não verificados; encerramentos limitados/incompletos não são apresentados como API esgotada. A cobertura é a registrada pela API na data, sem extrapolação para toda a população ou outros vídeos e usuários.

Validação offline, com uma thread e sem downloads:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_issue4.py tests/test_etapa1.py tests/test_ides.py tests/test_agregacao.py tests/test_streamlit.py
```

A regressão executa `main` duas vezes no mesmo destino: primeiro com VS Code e depois sem IDE; confere esquema, remoção das saídas anteriores, preservação de arquivos pessoais e painel com zero menções. Testa também mínimo elevado, ausência de classificados, fonte verificada/limitada/ausente, denominadores e o caso de um vídeo no painel.

Resultado: **47 testes e 9 subtestes passaram**. `git diff --check` também passou. A revisão integral por Richard e a integração por Gabriel permanecem pendentes.
