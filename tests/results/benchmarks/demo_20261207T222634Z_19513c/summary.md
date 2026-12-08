# Benchmark real DocFlow AI — demo_20261207T222634Z_19513c

| Indicador | Valor |
|---|---:|
| PDFs submetidos | 12 |
| JSONs observados no S3 | 12 |
| Status e regras corretos (gabarito) | 11/12 |
| Tempo total do lote (s) | 12.47 |
| Fase de upload (s) | 3.698 |
| Vazão observada (resultados/min) | 57.737 |
| Latência mediana desde upload (s) | 6.969 |
| P95 desde upload (s) | 8.678 |

**Como foi medido:** uploads em paralelo com 4 workers, seguidos de sondagens no S3 a cada 1.5 s. A latência é observada do lado do cliente e inclui atraso de polling; não é o tempo interno de Lambda, Textract ou Comprehend. A vazão corresponde à janela completa de submissão e processamento. **Sem cronometragem humana, não há percentual medido de ganho de produtividade manual.**

Detalhamento: `per_document.csv`. Evidências: arquivos `demo_*.json` desta pasta.
