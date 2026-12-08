# DocFlow AI

**Arquitetura de referência `v0.2.0` — UNIFOR · Sistemas Distribuídos / Computação em Nuvem (2026.2)**  
**Documentação atualizada em 07/12/2026 · AWS `us-east-2` (Ohio)**

O **DocFlow AI** é uma prova de conceito (PoC) *serverless* de **pré-validação de solicitações administrativas de aquisição**. Seu objetivo de negócio é reduzir a leitura, transcrição e conferência manual de dados, **identificando documentos que exigem revisão humana** e oferecendo informações estruturadas para integração com sistemas corporativos. O JSON não é o objetivo final: é o artefato de interoperabilidade e auditoria.

A demonstração utiliza um **lote de 12 PDFs sintéticos com gabarito previamente definido**: **7 válidos, 3 com total financeiro inconsistente e 2 com campo obrigatório ausente**. Cada PDF enviado ao Amazon S3 produz **um evento** e pode gerar **um JSON de resultado individual** em `results/`. A AWS Lambda executa, na nuvem, o **Amazon Textract** (OCR), o **Amazon Comprehend** (entidades e frases-chave em português) e as **regras determinísticas Python** (estruturação e validação financeira). A API REST protegida por IAM disponibiliza os resultados.

> **Estado comprovado:** o fluxo completo **S3 → Lambda → Textract → Comprehend → validador Python → JSON no S3** foi executado na AWS com documento sintético; `GET /documents/{document_id}` retornou **HTTP 200** para documento existente e **HTTP 404** para inexistente; **3 testes unitários foram aprovados** com `pytest`. A suíte de 12 PDFs e os scripts de benchmark estão preparados para avaliar o lote completo; **nenhum tempo, throughput, acurácia de lote ou ganho de produtividade é assumido como medido sem executar a rodada e conferir os relatórios**.

## 1. Arquitetura e serviços

[**Abrir diagrama editável da arquitetura (.drawio)**](docs/arquitetura-docflow-ai.drawio) — importe em [diagrams.net](https://app.diagrams.net/) por **File → Open From → Device**. O diagrama destaca o **lote de 12 PDFs**, os **dois serviços de IA ativos na AWS** e a separação entre processamento automático e consulta autenticada. O Amazon Bedrock **não faz parte desta arquitetura**.

```text
Notebook / CLI: 12 PDFs sintéticos + manifesto de gabarito
            | upload de cada PDF
            v
AWS Cloud (us-east-2)
  Amazon S3: uploads/<id>.pdf
            | S3 ObjectCreated (prefixo uploads/)
            v
  AWS Lambda: docflow-ai-dev-process_document (Chalice)
            | 1. textract_service.extract_text()
            +----> Amazon Textract / DetectDocumentText
            |      OCR: texto, linhas, página, score
            | 2. comprehend_service.analyze_text(text)
            +----> Amazon Comprehend / DetectEntities + DetectKeyPhrases
            |      NLP (pt): entidades, frases-chave e scores
            | 3. document_validator.extract_document_fields(text)
            +----> Python / Decimal: 8 campos, total, status
            v
  Amazon S3: results/<id>.json  (um resultado por documento)
            ^
            | s3:GetObject pela Lambda REST
  AWS Lambda REST: docflow-ai-dev <--- Amazon API Gateway
                                             ^
                                             | GET /documents/{document_id}
                                             | IAM / SigV4
                                      Notebook / cliente

Notebook / benchmark: recupera os JSONs e compara ao
  tests/expected/lote_12_manifest.json (gabarito independente)
```

| Componente | Responsabilidade | Situação v0.2.0 |
|---|---|---|
| Amazon S3 + notificações | Entrada `uploads/`, saída `results/`, evento `ObjectCreated` | **Validado** |
| AWS Chalice + Lambda | Orquestrar serviços e publicar API REST | **Validado** |
| Amazon Textract | OCR, blocos de texto e confiança por linha | **Validado** |
| Amazon Comprehend | Entidades e frases-chave (`pt`) | **Validado** |
| `document_validator.py` | Campos estruturados e cálculo com `Decimal` | **Validado** |
| API Gateway + IAM | GET autenticado e tratamento 404 | **Validado** |
| Testes / benchmark | `pytest` local e processamento dos 12 PDFs na AWS, com gabarito e métricas | **pytest validado; lote deve ser medido em execução real** |

**Os dois serviços de IA são invocados pela Lambda na AWS, não pelo comando de download do JSON.** O Textract reconhece o texto; o Comprehend acrescenta sinais semânticos (não decide a validade financeira); o `document_validator.py` estrutura campos com base em rótulos e aplica regras predefinidas sobre o texto do Textract. A extração determinística foi feita para o **formato rotulado da solicitação sintética**; não é um extrator universal. Os escores de confiança fornecidos pelos serviços não representam, sozinhos, acurácia independente.

## 2. Estrutura do projeto

```text
docflow-ai/
├── .chalice/config.json               # Stage dev, role IAM e variáveis Lambda
├── .env                               # Somente local; NÃO versionar
├── .gitignore
├── app.py                             # S3 event e API REST /health, /documents/{id}
├── chalicelib/
│   ├── textract_service.py
│   ├── comprehend_service.py
│   ├── document_validator.py
│   └── bedrock_service.py             # Legado experimental, fora do fluxo ativo (se presente)
├── scripts/
│   ├── activate.sh                    # Carrega .env, ativa venv, valida AWS login
│   ├── test_comprehend.py
│   ├── test_documents_api.py          # GET SigV4
│   ├── run_batch_benchmark.py         # Lote real S3/Lambda/IA + gabarito
│   ├── measure_manual.py              # Cronometragem humana (2 PDFs no vídeo)
│   ├── compare_performance.py
│   ├── plot_performance.py
│   └── test_bedrock.py                # Histórico experimental, se presente
├── tests/
│   ├── samples/solicitacao_001.pdf    # Documento de referência
│   ├── samples/lote_12/              # 12 PDFs sintéticos de aquisição
│   ├── expected/lote_12_manifest.json # Gabarito independente
│   ├── results/benchmarks/           # Resultados por rodada (gerados localmente)
│   └── unit/test_document_validator.py
├── docs/
│   ├── arquitetura-docflow-ai.drawio
│   ├── OBJETIVO_NEGOCIO.md           # Caso de uso real e hipótese de valor
│   ├── negocio/ROTEIRO_VIDEO_DEMO.md # Roteiro operacional de gravação
│   └── iam/README.md                  # Inventário de usuários, roles e políticas
├── requirements.txt
├── requirements-dev.txt               # pytest
└── README.md
```

**Observação:** a árvore acima descreve a estrutura esperada após incorporar os pacotes de massa/benchmark e roteiro; alguns arquivos experimentais podem variar conforme o checkout. Confira com `git ls-files`. A pasta `.chalice/deployed/`, o cache Python, `.pytest_cache/`, credenciais e arquivos locais de configuração devem ficar fora do Git. O projeto usa uma role IAM preexistente; o JSON de suas políticas é documentado em `docs/iam/`, mas **não é aplicado automaticamente** pelo deploy.

## 3. Configuração inicial e autenticação

Pré-requisitos: Bash/Linux, Python 3.10, AWS CLI v2, AWS Chalice (validado com 1.34.0), Boto3, perfil `unifor-dev` e permissões IAM do laboratório. O ambiente virtual de referência é `~/data-science/academic/unifor/venv310`.

Crie um `.env` **não versionado** na raiz:

```dotenv
AWS_PROFILE=unifor-dev
AWS_DEFAULT_REGION=us-east-2
AWS_REGION=us-east-2
CHALICE_STAGE=dev
DOCFLOW_BUCKET=unifor-docflow-ai-413981137119
```

**Não coloque senha AWS, access key, secret key, session token ou dados pessoais no `.env`.**

```bash
cd ~/data-science/academic/unifor/chalice/docflow-ai
git check-ignore .env
chmod 600 .env
source scripts/activate.sh
aws sts get-caller-identity
aws s3api head-bucket --bucket "$DOCFLOW_BUCKET"
chalice --version
python -c 'import boto3; print("Boto3 OK")'
```

O script `activate.sh` carrega o `.env`, ativa o venv, usa o perfil configurado, valida a identidade e, quando necessário, executa `aws login --profile unifor-dev`, recorrendo a `--remote` caso o fluxo convencional falhe. O login pode exigir navegador/MFA; não promete autenticação não interativa. **Use `source`, não `bash`,** para manter as variáveis no shell atual.

**Identidade confirmada:** `arn:aws:iam::413981137119:user/unifor-chalice-dev`.

## 4. Implantação e API

O stage `dev` utiliza a role `arn:aws:iam::413981137119:role/unifor-docflow-lambda-execution`. O bucket e a região são recursos do laboratório já provisionados.

```bash
python -m compileall -q app.py chalicelib/
chalice deploy --stage "$CHALICE_STAGE"
curl -i https://ymb6r7zv8a.execute-api.us-east-2.amazonaws.com/api/health
```

A implantação testada atualiza duas Lambdas: `docflow-ai-dev-process_document` e `docflow-ai-dev`. A rota `/health` respondeu **HTTP 200** com `{"status":"ok"}`.

### Processar novo documento

Use um identificador inédito (não repita a chave de saída de testes anteriores):

```bash
export DOC_ID="solicitacao_demo_$(date +%Y%m%d_%H%M%S)"
aws s3 cp tests/samples/solicitacao_001.pdf \
  "s3://$DOCFLOW_BUCKET/uploads/$DOC_ID.pdf"
# A geração é assíncrona: repita a consulta se a Lambda ainda não terminou.
aws s3api head-object --bucket "$DOCFLOW_BUCKET" \
  --key "results/$DOC_ID.json"
aws s3 cp "s3://$DOCFLOW_BUCKET/results/$DOC_ID.json" - \
  | jq '{processing_status, ai_services, analise_estruturada}'
python scripts/test_documents_api.py "$DOC_ID"
```

Os eventos S3 são assíncronos. Se o objeto ainda não existir, confira a saída do Chalice/CloudWatch e tente a leitura novamente; se já existir, use outro `DOC_ID` ou confira `LastModified` para evitar confundir resultados antigos com os novos.

**Resultado v3 observado:** `processing_status="completed"`, `ai_services=["Amazon Textract","Amazon Comprehend"]`, campos estruturados e `validacao.status="valid"`.

### Consultar o resultado com IAM/SigV4

A rota `GET /documents/{document_id}` exige assinatura AWS Signature V4 e permissão `execute-api:Invoke`; um `curl` anônimo não funciona como teste autenticado. Use o script Boto3/Botocore:

```bash
python scripts/test_documents_api.py solicitacao_001_v3
# Validado: HTTP 200 e JSON completo

python scripts/test_documents_api.py documento_inexistente
# Validado: HTTP 404 {"error":"Documento nao encontrado"}
```

O retorno HTTP 404 depende de acesso `s3:GetObject` para `results/*` e de `s3:ListBucket` restrito à listagem do prefixo `results/`, pois sem a permissão de listagem o S3 pode responder 403 para uma chave ausente. A rota `/health` é pública; **não publique documentos reais neste laboratório sem controles adicionais de privacidade**.

## 5. Testes e evidências

### Teste sintético de referência

O documento de uma página contém a solicitação `001/2026` da Coordenadoria de Tecnologia, emitida em `23/11/2026`, para aquisição de **5 notebooks**, a **R$ 4.500,00** por unidade, totalizando **R$ 22.500,00**, com prazo de **30 dias**. A extração do Textract encontrou as dez linhas esperadas. O Comprehend retornou entidades como a data, quantidade, valores e prazo, além de frases-chave.

A validação determinística resulta em:

```json
{
  "documento": {
    "numero": "001/2026",
    "quantidade": 5,
    "valor_unitario": "4500.00",
    "valor_total": "22500.00"
  },
  "validacao": {
    "campos_ausentes": [],
    "valor_total_calculado": "22500.00",
    "valor_total_consistente": true,
    "status": "valid"
  }
}
```

O JSON acima é um **recorte** dos campos observados, não o resultado completo. Os registros completos ficam em `tests/results/` e em `s3://.../results/`.

### Pytest — três cenários aprovados

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/unit/ -v
```

Execução observada em 30/11/2026: **3 passed in 0.02s** (`pytest 9.2.0`, Python 3.10.12).

| Cenário | Resultado esperado | Observado |
|---|---|---|
| Documento completo e valores corretos | `valid`, total consistente | **PASSED** |
| Total informado R$ 23.000,00 em vez de R$ 22.500,00 | `review_required`, inconsistente | **PASSED** |
| Campo `Quantidade` ausente | `review_required`, não calculável | **PASSED** |

Esses **testes unitários não invocam AWS**. A integração com a AWS foi validada separadamente usando o arquivo `solicitacao_001_v3.pdf`, a Lambda e a API REST. PDFs de integração para os cenários de divergência e ausência ainda são uma evolução futura.

## 6. Massa de 12 PDFs: gabarito e teste integrado na AWS

O lote é um conjunto **sintético controlado** de 12 solicitações de aquisição, com um resultado esperado registrado **antes** da execução no arquivo `tests/expected/lote_12_manifest.json`:

| Cenário | Quantidade | Resultado esperado |
|---|---:|---|
| Solicitações consistentes | 7 | `valid` |
| Total declarado diferente de quantidade × valor unitário | 3 | `review_required` |
| Campo obrigatório ausente | 2 | `review_required` |

Cada PDF em `tests/samples/lote_12/` é enviado individualmente ao S3. São **12 execuções por evento**, não um PDF de 12 páginas. O benchmark pode fazer os uploads em paralelo (`--workers 4`); isso não significa que exista uma Lambda única para o lote nem garante quatro execuções Lambda simultâneas.

### Conferir a massa e o gabarito

```bash
find tests/samples/lote_12 -type f -name '*.pdf' | wc -l
jq -r '.documents[] | [.document_id, .scenario, .expected_status] | @tsv' \
  tests/expected/lote_12_manifest.json | column -t -s $'\t'
python -m pytest tests/unit/ -v
```

### Executar o benchmark integrado na AWS (cobranças possíveis)

```bash
python scripts/run_batch_benchmark.py \
  --workers 4 --poll-seconds 1.5 --timeout-seconds 240
```

O script cria um ID **novo por rodada**, envia os PDFs, aguarda `results/<id>.json`, compara status, consistência, campos ausentes e a presença dos dois serviços de IA, e grava os relatórios em `tests/results/benchmarks/demo_*/`. Os **campos financeiros individuais** devem ser conferidos adicionalmente contra o manifesto quando isso fizer parte da conclusão de qualidade.

```bash
export RODADA="$(find tests/results/benchmarks -mindepth 1 -maxdepth 1 \
  -type d -name 'demo_*' -printf '%T@ %p\n' \
  | sort -nr | head -1 | cut -d' ' -f2-)"
cat "$RODADA/summary.md"
cat "$RODADA/summary.json" | jq '{documents_submitted, documents_with_result, documents_matching_gabarito, total_batch_elapsed_seconds, throughput_results_per_minute, median_observed_latency_from_upload_seconds, p95_observed_latency_from_upload_seconds}'
head -n 5 "$RODADA/per_document.csv"
```

### Exibir os resultados pela API REST (IAM/SigV4)

```bash
export DOC_ID="$(head -n 1 "$RODADA/ids.txt")"
python scripts/test_documents_api.py "$DOC_ID"   # HTTP 200 esperado
python scripts/test_documents_api.py documento_inexistente  # HTTP 404 esperado
```

A existência do JSON remoto comprova o término da execução correspondente, mas **não prova sozinho que todos os campos foram extraídos corretamente**. Para isso use a comparação ao gabarito e registre as divergências, se houver. `summary.json` contém os tempos observados **do cliente** (incluindo uploads, espera/polling e comunicação), não o tempo exclusivo da Lambda.

## 7. Medição manual e vídeo de desempenho

A gravação prevê conferência **manual, cronometrada e realizada ao vivo de dois PDFs**: um válido (`001`) e um com total inconsistente (`008`). A medição começa com a abertura/conferência e termina após registrar a decisão, sem consultar o gabarito durante a tarefa.

```bash
python scripts/measure_manual.py \
  --documents solicitacao_lote_001 solicitacao_lote_008
```

O arquivo `tests/results/benchmarks/manual_times.csv` deve conter **tempos realmente cronometrados**. Se houver exemplos hipotéticos no repositório, não os apresente como observações humanas. Para comparar e plotar com uma rodada AWS já executada:

```bash
python -m pip install matplotlib
python scripts/compare_performance.py "$RODADA/summary.json" \
  --manual-csv tests/results/benchmarks/manual_times.csv
python scripts/plot_performance.py "$RODADA/summary.json" \
  --manual-csv tests/results/benchmarks/manual_times.csv
xdg-open "$RODADA/performance_comparison.png"
```

**Interpretação responsável:** o tempo AWS representa o processamento automatizado do lote de 12 documentos; o tempo manual representa **apenas dois documentos observados**. A estimativa de conferência humana para 12 documentos é **projeção**, não medida; as tarefas não são integralmente equivalentes. Não proclame ganho de produtividade, qualidade ou custo comprovado sem uma comparação mais controlada. Roteiro de cenas: [`docs/negocio/ROTEIRO_VIDEO_DEMO.md`](docs/negocio/ROTEIRO_VIDEO_DEMO.md).

## 8. Segurança: políticas, grupos e role

A documentação de segurança está em **[docs/iam/README.md](docs/iam/README.md)**. Contém inventário de usuários, grupos, role de execução, associação conhecida de políticas, ações por serviço e **seis políticas JSON documentais**:

- `UniforDocFlowLambdaPolicy` — Textract, acesso a `uploads/*`, leitura/gravação em `results/*` e `s3:ListBucket` condicionado ao prefixo.
- `UniforDocFlowComprehendAccess` — `DetectEntities` e `DetectKeyPhrases`.
- `UniforDocFlowTextractAccess` — testes diretos de OCR pelo desenvolvedor.
- `UniforDocFlowApiReadAccess` — `execute-api:Invoke` no método GET de documentos.
- Políticas históricas/experimentais relacionadas ao Bedrock podem permanecer arquivadas em `docs/iam/`, mas **não participam do fluxo atual**.

A role Lambda também usa a política gerenciada `AWSLambdaBasicExecutionRole`. Políticas anteriormente usadas para criação do bucket e `iam:PassRole` estão inventariadas, mas não foram reconstruídas como se fossem exportações originais.

**Atenção:** os JSONs de `docs/iam/` são referências **sanitizadas/documentais**, baseadas nas configurações relatadas e verificações do projeto. Não contêm credenciais e não foram exportados diretamente da versão padrão de cada política na AWS. Antes de aplicar qualquer um deles, confira a política efetiva no IAM e a versão padrão.

## 9. Limites conhecidos

- **Formato de entrada:** o Textract síncrono utilizado atende ao caso de PDF de uma página e imagens compatíveis; documentos maiores exigem outro fluxo de processamento.
- **Comprehend:** os modelos NLP podem identificar entidades incompletas ou classificar valores monetários como `QUANTITY`. A associação dos valores a rótulos e a consistência financeira são feitas no Python, não pelo Comprehend.
- **Conversão monetária:** o validador utiliza `Decimal` e representa preços como strings no JSON para preservar precisão decimal.
- **Idempotência:** um mesmo nome-base pode sobrescrever o JSON anterior. Para processamento multiusuário, acrescentar identificadores únicos, tratamento de duplicações e rastreabilidade de tentativas.
- **Acesso à API:** `IAMAuthorizer` protege a rota de documentos, mas não implementa autorização granular por dono de documento. Não usar dados reais sem uma política de isolamento adequada.
- **Custos:** S3, Lambda, Textract e Comprehend podem gerar cobrança por execução.
- **Escopo de IA atual:** somente **Textract e Comprehend**. Não há Bedrock nem agentes generativos na arquitetura implantada.
- **Medições:** benchmark de 12 PDFs e medição manual de dois PDFs exigem execução na conta AWS e registro observacional; valores de gráficos simulados não podem ser tratados como evidência empírica.

## 10. Roadmap

- [x] Bucket, IAM e desenvolvimento com AWS Chalice.
- [x] Processamento por S3 Event → Lambda.
- [x] Textract OCR e Comprehend NLP em português.
- [x] Extração estruturada e validação monetária.
- [x] JSON no S3 e consulta REST IAM/SigV4 (HTTP 200/404).
- [x] Três testes unitários automatizados com pytest.
- [x] Documentação IAM, README e diagrama da v0.2.0.
- [x] Preparar 12 PDFs sintéticos e manifesto do gabarito (7 válidos / 3 inconsistentes / 2 incompletos).
- [x] Preparar scripts de benchmark AWS e conferência manual de 2 PDFs.
- [ ] Executar o lote de 12 PDFs na AWS e registrar `summary.json`, `per_document.csv` e divergências reais.
- [ ] Robustecer observabilidade, tratamento de falhas e idempotência.
- [ ] Produzir vídeo demonstrativo da disciplina.
- [ ] Medir o trabalho humano e consolidar gráfico com valores observados e projeções claramente identificadas.

## 11. Versionamento e reprodução

O projeto utiliza **`v0.2.0` como versão de referência da arquitetura**. Esta atualização do README documenta também a massa de testes e a preparação da demonstração. **Não recrie nem mova uma tag já publicada**: confira a tag e o estado do repositório antes de versionar a documentação.

```bash
python -m pytest tests/unit/ -v
git status -sb
git tag -l 'v0.2.0'
git add README.md
git diff --cached --check
git commit -m "docs: atualiza README com arquitetura e benchmark de 12 PDFs"
git push origin main
# Se a tag v0.2.0 já existir, preserve-a; use uma nova versão para mudanças posteriores.
```

Repositório: [unifor-aws-chalice-docflow-ai](https://github.com/sergio-raulino/unifor-aws-chalice-docflow-ai).

## 12. Referências oficiais

- [AWS Chalice](https://aws.github.io/chalice/)
- [Amazon S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Amazon Textract — DetectDocumentText](https://docs.aws.amazon.com/textract/latest/dg/API_DetectDocumentText.html)
- [Amazon Comprehend — DetectEntities](https://docs.aws.amazon.com/comprehend/latest/APIReference/API_DetectEntities.html)
- [Amazon Comprehend — DetectKeyPhrases](https://docs.aws.amazon.com/comprehend/latest/APIReference/API_DetectKeyPhrases.html)
- [API Gateway IAM authorization](https://docs.aws.amazon.com/apigateway/latest/developerguide/permissions.html)
- [AWS IAM policy evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)

---

**Integridade acadêmica:** os testes unitários e o processamento de referência são evidências já observadas. Os resultados de lote, tempos, índices de acerto, gráfico e produtividade humana precisam ser apurados em execuções reais; a projeção manual deve estar explicitamente identificada.
