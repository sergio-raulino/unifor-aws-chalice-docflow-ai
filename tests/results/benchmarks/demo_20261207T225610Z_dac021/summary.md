# Benchmark real DocFlow AI — demo_20261207T225610Z_dac021

| Indicador | Valor |
|---|---:|
| PDFs submetidos | 12 |
| JSONs observados no S3 | 12 |
| Status e regras corretos (gabarito) | 11/12 |
| Tempo total do lote (s) | 13.575 |
| Fase de upload (s) | 4.002 |
| Vazão observada (resultados/min) | 53.038 |
| Latência mediana desde upload (s) | 7.998 |
| P95 desde upload (s) | 9.277 |

**Como foi medido:** uploads em paralelo com 4 workers, seguidos de sondagens no S3 a cada 1.5 s. A latência é observada do lado do cliente e inclui atraso de polling; não é o tempo interno de Lambda, Textract ou Comprehend. A vazão corresponde à janela completa de submissão e processamento. **Sem cronometragem humana, não há percentual medido de ganho de produtividade manual.**

Detalhamento: `per_document.csv`. Evidências: arquivos `demo_*.json` desta pasta.
