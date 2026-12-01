# DocFlow AI

**Versão candidata `v0.2.0` — UNIFOR · Sistemas Distribuídos / Computação em Nuvem (2026.2)**  
**Atualizado em 30/11/2026 · AWS `us-east-2` (Ohio)**

O **DocFlow AI** é uma aplicação *serverless* orientada a eventos para processamento e validação de documentos administrativos. Um PDF enviado ao Amazon S3 dispara uma AWS Lambda implantada com AWS Chalice; o **Amazon Textract** extrai o texto, o **Amazon Comprehend** identifica entidades e frases-chave em português, e regras Python extraem campos e verificam a consistência financeira. A saída é persistida no S3 e consultada por uma API REST autenticada via IAM.

> **Estado comprovado:** pipeline completo **S3 → Lambda → Textract → Comprehend → validação Python → JSON no S3** executado na AWS; rota autenticada `GET /documents/{document_id}` com **HTTP 200** para resultado existente e **HTTP 404** para inexistente; **3 testes unitários aprovados** com `pytest`. O **Amazon Bedrock não integra o pipeline**: em 30/11/2026, os modelos Nova Lite, Nova Micro e Nova 2 Lite retornaram `NOT_AUTHORIZED`, inclusive com falha de inferência no Playground como root. O chamado AWS estava `Unassigned` no último acompanhamento.

## 1. Arquitetura e serviços

[**Abrir diagrama editável da arquitetura (.drawio)**](docs/arquitetura-docflow-ai.drawio) — importe em [diagrams.net](https://app.diagrams.net/) por **File → Open From → Device**. O diagrama representa o fluxo validado e destaca o Bedrock como **bloqueado / fora da v0.2.0**.

```text
Documento PDF sintético
        │ Upload
        ▼
Amazon S3: uploads/*.pdf
        │ ObjectCreated (prefixo uploads/)
        ▼
AWS Lambda: docflow-ai-dev-process_document (AWS Chalice)
        ├── Amazon Textract: DetectDocumentText
        ├── Amazon Comprehend: DetectEntities + DetectKeyPhrases (pt)
        └── document_validator.py: extração por rótulos e validação Decimal
        │
        ▼
Amazon S3: results/<document_id>.json
        ▲
        │ s3:GetObject (role da Lambda)
AWS Lambda REST: docflow-ai-dev ── API Gateway ── cliente com SigV4/IAM
                                         GET /documents/{document_id}
                                         GET /health (pública)
```

| Componente | Responsabilidade | Situação v0.2.0 |
|---|---|---|
| Amazon S3 + notificações | Entrada `uploads/`, saída `results/`, evento `ObjectCreated` | **Validado** |
| AWS Chalice + Lambda | Orquestrar serviços e publicar API REST | **Validado** |
| Amazon Textract | OCR, blocos de texto e confiança por linha | **Validado** |
| Amazon Comprehend | Entidades e frases-chave (`pt`) | **Validado** |
| `document_validator.py` | Campos estruturados e cálculo com `Decimal` | **Validado** |
| API Gateway + IAM | GET autenticado e tratamento 404 | **Validado** |
| Amazon Bedrock | Interpretação generativa opcional | **Não integrado; conta não autorizada** |

A extração determinística de campos foi feita para o **formato rotulado da solicitação sintética**; não é um extrator universal e não deve ser confundida com geração de JSON pelo Comprehend. Os escores de confiança fornecidos pelos serviços não representam, sozinhos, acurácia independente.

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
│   └── bedrock_service.py             # Reservado; Bedrock não integrado
├── scripts/
│   ├── activate.sh                    # Carrega .env, ativa venv, valida AWS login
│   ├── test_comprehend.py
│   ├── test_documents_api.py          # GET SigV4
│   ├── test_bedrock.py                # Bloqueado pelo acesso da conta
│   └── test_docflow_analysis.py       # Experimento Textract → Bedrock
├── tests/
│   ├── samples/solicitacao_001.pdf    # PDF sintético de uma página
│   ├── results/                      # Evidências JSON sintéticas
│   └── unit/test_document_validator.py
├── docs/
│   ├── arquitetura-docflow-ai.drawio
│   └── iam/README.md                  # Inventário de usuários, roles e políticas
├── requirements.txt
├── requirements-dev.txt               # pytest
└── README.md
```

**Observação:** mantenha somente arquivos realmente existentes e revisados no seu checkout. A pasta `.chalice/deployed/`, o cache Python, `.pytest_cache/`, credenciais e arquivos locais de configuração devem ficar fora do Git. O projeto usa uma role IAM preexistente; o JSON de suas políticas é documentado em `docs/iam/`, mas **não é aplicado automaticamente** pelo deploy.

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
export DOC_ID=solicitacao_001_v3
aws s3 cp tests/samples/solicitacao_001.pdf   "s3://$DOCFLOW_BUCKET/uploads/$DOC_ID.pdf"
aws s3api head-object --bucket "$DOCFLOW_BUCKET"   --key "results/$DOC_ID.json"   --query '{LastModified:LastModified,ContentLength:ContentLength}'
aws s3 cp "s3://$DOCFLOW_BUCKET/results/$DOC_ID.json" /tmp/docflow-v3.json
jq '{processing_status,ai_services,analise_estruturada}' /tmp/docflow-v3.json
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

## 6. Segurança: políticas, grupos e role

A documentação de segurança está em **[docs/iam/README.md](docs/iam/README.md)**. Contém inventário de usuários, grupos, role de execução, associação conhecida de políticas, ações por serviço e **seis políticas JSON documentais**:

- `UniforDocFlowLambdaPolicy` — Textract, acesso a `uploads/*`, leitura/gravação em `results/*` e `s3:ListBucket` condicionado ao prefixo.
- `UniforDocFlowComprehendAccess` — `DetectEntities` e `DetectKeyPhrases`.
- `UniforDocFlowTextractAccess` — testes diretos de OCR pelo desenvolvedor.
- `UniforDocFlowApiReadAccess` — `execute-api:Invoke` no método GET de documentos.
- `UniforDocFlowBedrockReadAccess` — consultas de modelos e perfis, sem inferência.
- `UniforDocFlowBedrockInvokeNovaLite` — política existente para inferência, **não resolve o bloqueio da conta**.

A role Lambda também usa a política gerenciada `AWSLambdaBasicExecutionRole`. Políticas anteriormente usadas para criação do bucket e `iam:PassRole` estão inventariadas, mas não foram reconstruídas como se fossem exportações originais.

**Atenção:** os JSONs de `docs/iam/` são referências **sanitizadas/documentais**, baseadas nas configurações relatadas e verificações do projeto. Não contêm credenciais e não foram exportados diretamente da versão padrão de cada política na AWS. Antes de aplicar qualquer um deles, confira a política efetiva no IAM e a versão padrão.

## 7. Limites conhecidos e Bedrock

- **Formato de entrada:** o Textract síncrono utilizado atende ao caso de PDF de uma página e imagens compatíveis; documentos maiores exigem outro fluxo de processamento.
- **Comprehend:** os modelos NLP podem identificar entidades incompletas ou classificar valores monetários como `QUANTITY`. A associação dos valores a rótulos e a consistência financeira são feitas no Python, não pelo Comprehend.
- **Conversão monetária:** o validador utiliza `Decimal` e representa preços como strings no JSON para preservar precisão decimal.
- **Idempotência:** um mesmo nome-base pode sobrescrever o JSON anterior. Para processamento multiusuário, acrescentar identificadores únicos, tratamento de duplicações e rastreabilidade de tentativas.
- **Acesso à API:** `IAMAuthorizer` protege a rota de documentos, mas não implementa autorização granular por dono de documento. Não usar dados reais sem uma política de isolamento adequada.
- **Custos:** S3, Lambda, Textract e Comprehend podem gerar cobrança por execução.
- **Amazon Bedrock:** em 30/11, Nova Lite, Nova Micro e Nova 2 Lite retornaram `authorizationStatus=NOT_AUTHORIZED`, embora acordo, elegibilidade e região estivessem `AVAILABLE`. `Converse` e Playground (com root) falharam com `ValidationException: Error 002`. O chamado com o suporte estava `Unassigned`; **não existe integração funcional do Bedrock na v0.2.0**.

## 8. Roadmap

- [x] Bucket, IAM e desenvolvimento com AWS Chalice.
- [x] Processamento por S3 Event → Lambda.
- [x] Textract OCR e Comprehend NLP em português.
- [x] Extração estruturada e validação monetária.
- [x] JSON no S3 e consulta REST IAM/SigV4 (HTTP 200/404).
- [x] Três testes unitários automatizados com pytest.
- [x] Documentação IAM, README e diagrama da v0.2.0.
- [ ] Testar PDFs sintéticos com valores inconsistentes/campos ausentes pelo pipeline completo.
- [ ] Robustecer observabilidade, tratamento de falhas e idempotência.
- [ ] Produzir vídeo demonstrativo da disciplina.
- [ ] Reavaliar Bedrock após autorização AWS, caso ainda agregue valor ao projeto.

## 9. Versionamento e reprodução

Esta documentação prepara a tag **`v0.2.0`**; ela só deve ser criada após o commit e push dos arquivos efetivamente revisados.

```bash
python -m pytest tests/unit/ -v
git status
git add README.md docs/arquitetura-docflow-ai.drawio docs/iam/
git diff --cached --check
git commit -m "docs: consolida arquitetura e seguranca da v0.2.0"
git push origin main
git tag -a v0.2.0 -m "DocFlow AI v0.2.0: Textract Comprehend validacao API e testes"
git push origin v0.2.0
```

Repositório: [unifor-aws-chalice-docflow-ai](https://github.com/sergio-raulino/unifor-aws-chalice-docflow-ai).

## 10. Referências oficiais

- [AWS Chalice](https://aws.github.io/chalice/)
- [Amazon S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Amazon Textract — DetectDocumentText](https://docs.aws.amazon.com/textract/latest/dg/API_DetectDocumentText.html)
- [Amazon Comprehend — DetectEntities](https://docs.aws.amazon.com/comprehend/latest/APIReference/API_DetectEntities.html)
- [Amazon Comprehend — DetectKeyPhrases](https://docs.aws.amazon.com/comprehend/latest/APIReference/API_DetectKeyPhrases.html)
- [API Gateway IAM authorization](https://docs.aws.amazon.com/apigateway/latest/developerguide/permissions.html)
- [AWS IAM policy evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)

---

**Integridade acadêmica:** todos os itens marcados como validados correspondem aos testes relatados com execução real ou local. Funcionalidades futuras e o impedimento do Bedrock são explicitamente identificados.
