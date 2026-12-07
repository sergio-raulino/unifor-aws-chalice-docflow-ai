# DocFlow AI — Roteiro operacional para vídeo final (10–14 minutos)

> **Objetivo de negócio:** demonstrar a viabilidade de **pré-validar solicitações administrativas de aquisição** automaticamente: extrair texto, identificar informações, estruturar campos e sinalizar inconsistências para revisão humana. **O JSON é uma interface de integração, não a finalidade de negócio.**
>
> **O que o vídeo prova:** execução real na AWS de **12 PDFs sintéticos** e comparação contra gabarito; resultados acessíveis por API autenticada; comparação de desempenho entre um **lote AWS medido** e uma **projeção manual baseada em dois PDFs cronometrados no vídeo**. Não afirmar que a projeção é ganho comprovado de produtividade.

## 0. Preparação ANTES da gravação (não filmar login)

Entre na pasta do repositório e prepare a sessão sem transmitir telas ou URLs temporárias de autenticação:

```bash
cd ~/data-science/academic/unifor/chalice/docflow-ai
source scripts/activate.sh
```

Verifique que o projeto contém os arquivos de massa, as rotas e as ferramentas:

```bash
find tests/samples/lote_12 -maxdepth 1 -name '*.pdf' | wc -l
ls -l tests/expected/lote_12_manifest.json \
  scripts/run_batch_benchmark.py \
  scripts/measure_manual.py \
  scripts/compare_performance.py \
  scripts/plot_performance.py
python -m pytest tests/unit/ -q
```

O total esperado é **12 PDFs**, e os três testes unitários existentes devem passar. Para cronometrar **somente dois PDFs**, use a versão de `scripts/measure_manual.py` incluída neste pacote, que aceita `--documents`. **Substitua o script antigo antes de gravar**; o antigo cronometra três PDFs e não aceita esse argumento.

Confirme o ambiente sem exibir o fluxo de login:

```bash
aws sts get-caller-identity --query '{Conta:Account,Identidade:Arn}' --output table
printf 'AWS_REGION=%s | STAGE=%s | BUCKET=%s\n' "$AWS_REGION" "$CHALICE_STAGE" "$DOCFLOW_BUCKET"
chalice url --stage dev
```

Confira previamente que o endpoint REST e o processamento com Textract + Comprehend já estão implantados. Abra em janelas: VS Code com diagrama `.drawio`, terminal para comandos e, **se houver permissão IAM**, CloudWatch Logs da função `docflow-ai-dev-process_document`. Evite mostrar `.env`, tokens, URLs de `aws login`, cookies e segredos. O ID da conta e os nomes de recursos não são credenciais, mas podem ser ocultados da gravação por discrição.

**Custos:** cada nova execução do lote dispara processamento AWS (Lambda, Textract, Comprehend e armazenamento). Execute apenas as rodadas necessárias.

---

## Cena 1 — Problema de negócio e proposta (1 min)

**Mostrar:** `docs/OBJETIVO_NEGOCIO.md` (ou a cópia existente em `docs/negocio/`).

**Fala sugerida:** “Uma equipe administrativa precisa ler solicitações em PDF, copiar informações, conferir valores e identificar documentos incompletos. O DocFlow AI propõe automatizar a triagem inicial e disponibilizar os dados em API para integração. Casos com inconsistências são enviados à revisão humana.”

**Provar:** há uma finalidade de negócio além de converter PDF em JSON; a solução é uma **PoC** para um layout conhecido, não uma plataforma que compreende qualquer documento.

## Cena 2 — Arquitetura REAL em nuvem (1–2 min)

**Mostrar:** `docs/arquitetura-docflow-ai.drawio` aberto graficamente.

**Explicar, nesta ordem:**

1. Notebook/CLI envia PDF para `s3://<bucket>/uploads/`.
2. Evento `ObjectCreated` dispara a Lambda **`docflow-ai-dev-process_document`**.
3. **Dentro da AWS**, a Lambda chama **Textract** (`DetectDocumentText`), e usa o texto retornado para chamar **Comprehend** (`DetectEntities` e `DetectKeyPhrases`, idioma `pt`).
4. A **mesma Lambda** roda `document_validator.py` (campos rotulados, `Decimal`, status `valid` / `review_required`).
5. A Lambda grava `results/<document_id>.json` no S3.
6. Separadamente, API Gateway e Lambda REST `docflow-ai-dev` consultam esse JSON por rota autenticada com IAM.

**Provar:** existem **dois serviços AWS de IA distintos**. O Chalice é o framework de implantação, não uma execução local dos PDFs. **Bedrock não participa da arquitetura atual.**

## Cena 3 — Massa de teste e dois PDFs para a revisão manual (1 min)

**Mostrar:** a pasta com 12 documentos e o manifesto. Execute:

```bash
find tests/samples/lote_12 -name '*.pdf' | sort
python - <<'PY'
import json
from collections import Counter
m = json.load(open('tests/expected/lote_12_manifest.json', encoding='utf-8'))
print('Total:', len(m['documents']))
print('Cenários:', dict(Counter(d['scenario'] for d in m['documents'])))
PY
python -m pytest tests/unit/ -v
```

**Esperado do gabarito:** **7 válidos, 3 com total inconsistente, 2 com campos ausentes**. `pytest`: **3 testes unitários**. Esses testes unitários são locais; não correspondem ao benchmark AWS.

**Selecionar para conferência manual filmada:**

- `tests/samples/lote_12/solicitacao_lote_001.pdf` — **válido**.
- `tests/samples/lote_12/solicitacao_lote_008.pdf` — **total inconsistente**.

**Não leia o manifesto durante a conferência manual cronometrada**, para não contaminar a medição com a resposta conhecida. Ele pode ser mostrado antes apenas para explicar a distribuição dos cenários, sem detalhar as respostas desses dois documentos.

## Cena 4 — Coleta MANUAL de dois PDFs com cronômetro (2–3 min)

**Antes de começar:** deixe os dois PDFs disponíveis para abrir em um visualizador. A tarefa manual deve ser comparável à saída estruturada: ler campos necessários (número/data/unidade/objeto/quantidade/valores/prazo), calcular **quantidade × valor unitário** e decidir `valid` ou `review_required`. Não usar OCR, Comprehend, JSON ou gabarito para decidir. É permitido usar calculadora comum, desde que informado no vídeo.

**Executar com gravação de tela ligada:**

```bash
python scripts/measure_manual.py \
  --documents solicitacao_lote_001 solicitacao_lote_008
```

Para **cada PDF**, o script:

1. Indica o arquivo a abrir; abra-o no leitor de PDFs.
2. Aguarda **ENTER para iniciar a cronometragem**.
3. Você lê, confere os dados, calcula e decide.
4. Digite `valid` ou `review_required` **quando terminar**: isso **encerra a cronometragem** e registra o veredito.

**Mostrar o registro real:**

```bash
cat tests/results/benchmarks/manual_times.csv
```

As colunas incluem `document_id`, `seconds`, `manual_status` e `measured_at_utc`. **O arquivo anterior, se contiver tempos simulados, será sobrescrito pelas duas medições reais.** Guarde uma cópia separada apenas se precisar preservar exemplos; nunca use números simulados como medição na apresentação.

**Provar:** existe um tempo humano **observado para exatamente dois documentos**, incluindo a decisão. Não afirmar que esses tempos representam a média populacional ou comprovam economia de trabalho.

## Cena 5 — Processar os 12 PDFs na AWS (3–4 min)

Execute **uma rodada nova**:

```bash
python scripts/run_batch_benchmark.py \
  --workers 4 \
  --poll-seconds 1.5 \
  --timeout-seconds 240
```

O benchmark envia os PDFs com IDs únicos, aguarda os JSONs no S3 e compara o status e as regras com `tests/expected/lote_12_manifest.json`.

**Localizar automaticamente a pasta da rodada mais recente:**

```bash
export RODADA=$(find tests/results/benchmarks -maxdepth 1 -type d \
  -name 'demo_*' | sort | tail -n 1)
printf 'Rodada selecionada: %s\n' "$RODADA"
test -f "$RODADA/summary.json" && test -f "$RODADA/ids.txt"
```

**Mostrar dados medidos, não estimados:**

```bash
cat "$RODADA/summary.md"
jq '{run_id, documents_submitted, documents_with_result,
  documents_matching_gabarito, documents_failed_or_missing,
  total_batch_elapsed_seconds, throughput_results_per_minute,
  median_observed_latency_from_upload_seconds,
  p95_observed_latency_from_upload_seconds}' "$RODADA/summary.json"
```

**Provar:** quantos JSONs realmente ficaram disponíveis, quantos concordaram com o gabarito e o tempo de ponta a ponta **observado do lado cliente**. O tempo inclui uploads e polling; não é exclusivamente o tempo de execução da Lambda. `--workers 4` é paralelismo **de upload** e não prova que quatro Lambdas executaram simultaneamente.

Se houver falhas, mostre o resultado e registre o motivo; **não altere o gabarito para forçar aprovação**. A gravação pode mostrar erro real de parser/OCR como descoberta de engenharia.

**Opcional — CloudWatch:**

```bash
aws logs tail /aws/lambda/docflow-ai-dev-process_document \
  --since 15m --region us-east-2
```

Se não houver permissão, apresente os resultados persistidos no S3; **não use root só para demonstrar**.

## Cena 6 — Validar um JSON e a API autenticada (1 min)

Pegue um ID **real dessa rodada**:

```bash
export DOC_ID=$(head -n 1 "$RODADA/ids.txt")
printf 'Documento escolhido: %s\n' "$DOC_ID"
python scripts/test_documents_api.py "$DOC_ID"
```

Mostre as informações relevantes do JSON baixado da AWS em vez de percorrer a resposta longa da API:

```bash
aws s3 cp "s3://$DOCFLOW_BUCKET/results/$DOC_ID.json" - | \
  jq '{source, processing_status, ai_services,
       analise_estruturada, quantidade_entidades: (.comprehend.entities | length),
       quantidade_frases_chave: (.comprehend.key_phrases | length)}'
```

Demonstre o caso inexistente:

```bash
python scripts/test_documents_api.py documento_inexistente
```

**Provar:** documento existente retorna **HTTP 200**, documento ausente retorna **HTTP 404**, consulta autenticada pela IAM, e o resultado contém **Textract + Comprehend + validação**. Se o script imprimir o corpo completo, destaque o HTTP e depois use `jq` para exibir um resumo.

## Cena 7 — Gerar e exibir o gráfico de desempenho (1–2 min)

**Pré-requisito:** já existir `$RODADA/summary.json` produzido pela AWS e `manual_times.csv` gerado **no vídeo**, com dois documentos de tempos reais.

```bash
python -m pip install matplotlib
python scripts/compare_performance.py "$RODADA/summary.json" \
  --manual-csv tests/results/benchmarks/manual_times.csv
python scripts/plot_performance.py "$RODADA/summary.json" \
  --manual-csv tests/results/benchmarks/manual_times.csv
xdg-open "$RODADA/performance_comparison.png"
```

**Como explicar o gráfico:**

- **Barra AWS:** tempo **real** para obter o lote de 12 documentos (inclui uploads/polling).
- **Barra manual:** média real dos **2 PDFs cronometrados**, multiplicada por 12 — **projeção**, não medição de 12 documentos.
- **Razão projetada:** relação ilustrativa entre esses dois tempos, **não** uma comprovação científica de ganho de produtividade.
- **Qualidade:** informe separadamente o número `documents_matching_gabarito / documents_submitted` e eventuais divergências.

**Fala sugerida:** “Nosso experimento mediu o tempo do lote automatizado de 12 PDFs na AWS. Para obter uma referência humana, cronometrei manualmente dois PDFs no mesmo vídeo. O gráfico compara uma medida real da nuvem com uma projeção manual explicitamente identificada. Ainda precisamos ampliar a amostra humana, padronizar as tarefas e avaliar custo e qualidade para quantificar ganho real de produtividade.”

## Cena 8 — Conclusão e limitações (1 min)

**Concluir:** o projeto demonstra a viabilidade técnica da triagem automatizada de solicitações em formato conhecido, com dois serviços de IA AWS, processamento por eventos, validação financeira e API protegida. Em documentos inconsistentes, o resultado **deve sinalizar revisão**, não aprovação automática.

**Limites declarados:** massa sintética de uma página e layout controlado; benchmark pequeno; medição manual de dois exemplos; possível efeito da familiaridade com os documentos; custos e escalabilidade ainda não avaliados extensivamente.

**Próximos passos:** novas variantes de layout, mais conferências manuais reais, métricas campo a campo (precisão/recall), custo por documento, observabilidade e documentos reais devidamente anonimizados/autorizados.

---

## Cola rápida — sequência de comandos para o terminal

```bash
# Execute login ANTES de gravar; inicie a gravação já com sessão autenticada.
cd ~/data-science/academic/unifor/chalice/docflow-ai
source scripts/activate.sh

# Evidência local: 12 PDFs + 3 testes de regra
find tests/samples/lote_12 -name '*.pdf' | wc -l
python -m pytest tests/unit/ -v

# Coleta manual REAL de 2 PDFs (script atualizado deste pacote)
python scripts/measure_manual.py --documents solicitacao_lote_001 solicitacao_lote_008
cat tests/results/benchmarks/manual_times.csv

# Benchmark do lote NA AWS
python scripts/run_batch_benchmark.py --workers 4 --poll-seconds 1.5 --timeout-seconds 240
export RODADA=$(find tests/results/benchmarks -maxdepth 1 -type d -name 'demo_*' | sort | tail -n 1)
cat "$RODADA/summary.md"

# Evidência API + JSON
export DOC_ID=$(head -n 1 "$RODADA/ids.txt")
python scripts/test_documents_api.py "$DOC_ID"
python scripts/test_documents_api.py documento_inexistente
aws s3 cp "s3://$DOCFLOW_BUCKET/results/$DOC_ID.json" - | jq '{processing_status, ai_services, analise_estruturada}'

# Comparação medida/projeção + gráfico
python scripts/compare_performance.py "$RODADA/summary.json" --manual-csv tests/results/benchmarks/manual_times.csv
python scripts/plot_performance.py "$RODADA/summary.json" --manual-csv tests/results/benchmarks/manual_times.csv
xdg-open "$RODADA/performance_comparison.png"
```

### Observação metodológica final

O experimento **não mede o mesmo conjunto de 12 documentos manual e automaticamente**. Também compara uma tarefa humana de conferência com o tempo de disponibilização automática de JSONs; são medidas úteis para demonstrar potencial, **não equivalentes**. Se o sistema classificar incorretamente algum documento, o erro deve constar da análise e o ganho jamais deve ser apresentado isolado da qualidade.
