# DocFlow AI

**Projeto acadêmico — Sistemas Distribuídos / Computação em Nuvem (UNIFOR, 2026.2)**

Aplicação *serverless*, orientada a eventos, para receber documentos administrativos no Amazon S3, extrair texto via Amazon Textract e armazenar resultados JSON auditáveis. O projeto utiliza **AWS Chalice** para implantar funções AWS Lambda e uma API REST.

> **Estado em 30/11/2026:** ambiente de desenvolvimento retomado com `source scripts/activate.sh`, autenticação IAM renovada com `aws login`, bucket S3 acessível, redeploy Chalice bem-sucedido e API `/health` respondendo `HTTP 200`. Upload de PDF sintético e leitura do JSON em `results/` também foram repetidos; como o objeto de saída já existia, a leitura isolada não demonstra, por si só, que o evento de 30/11 terminou — conferir `LastModified` e logs. O histórico do pipeline **S3 → Lambda → Textract → JSON** já foi validado em nuvem. **Amazon Bedrock ainda não foi revalidado em 30/11**: em 24/11, três modelos Nova retornaram `NOT_AUTHORIZED` e a inferência falhou com `Error 002`. Há contato/chamado encaminhado ao suporte AWS, sem confirmação de liberação. Amazon Comprehend permanece alternativa em avaliação.

## 1. Objetivos

- Demonstrar computação serverless com AWS Lambda e AWS Chalice.
- Demonstrar um fluxo **orientado a eventos**, disparado automaticamente pelo upload de um documento no S3.
- Extrair texto de PDFs de uma página e imagens compatíveis por meio do Amazon Textract.
- Registrar texto, linhas, páginas e escores de confiança para rastreabilidade.
- Evoluir para interpretação de campos, validação de regras e consulta via API REST.
- Atender ao requisito acadêmico de **pelo menos dois serviços de IA da AWS**; **até esta data, somente o Textract foi executado e comprovado** no DocFlow AI.

## 2. Arquitetura

[Abrir diagrama de arquitetura editável (.drawio)](docs/arquitetura-docflow-ai.drawio)

O arquivo `docs/arquitetura-docflow-ai.drawio` é editável no [diagrams.net (draw.io)](https://app.diagrams.net/). Abra com **File → Open From → Device**. O diagrama diferencia os componentes **implementados** dos **planejados** por linha contínua e tracejada.

### Fluxo implantado e testado

1. Um arquivo é enviado ao bucket `unifor-docflow-ai-413981137119` no prefixo `uploads/`.
2. O evento S3 `ObjectCreated` invoca automaticamente a Lambda `docflow-ai-dev-process_document` criada pelo Chalice.
3. A Lambda executa `textract:DetectDocumentText` sobre o documento.
4. O serviço coleta blocos `LINE`, com texto, confiança estimada e número da página.
5. A Lambda grava `results/<nome-do-arquivo>.json` no mesmo bucket.
6. O Chalice também implanta a Lambda REST `docflow-ai-dev` e disponibiliza a rota `/health`. **A rota de consulta aos resultados ainda está pendente.**

O evento está filtrado por `uploads/`, evitando que a gravação em `results/` reative o próprio processamento.

### Próxima evolução — não implementada

`S3 → Lambda Chalice → Textract → Bedrock → validação Python → JSON no S3`

O Bedrock deverá interpretar os campos da solicitação, enquanto a validação Python verificará, por exemplo, `quantidade × valor_unitario = valor_total`. A alternativa sob avaliação, se o acesso ao Bedrock continuar bloqueado, é **Textract + Comprehend + regras Python**; o Comprehend não fornece por si só a mesma extração generativa de JSON.

## 3. Tecnologias

| Serviço / ferramenta | Papel | Estado |
|---|---|---|
| Amazon S3 | Entrada `uploads/` e saída `results/` | **Validado** |
| Amazon S3 Event Notifications | Disparo `ObjectCreated` | **Validado** |
| AWS Lambda | Processamento por evento | **Validado** |
| AWS Chalice | Implantação de Lambda e API Gateway | **Validado** |
| Amazon Textract | OCR com linhas e confiança | **Validado** |
| Amazon API Gateway | Exposição da API Chalice; rota `/health` criada | **Implantado**; teste HTTP recomendado |
| Amazon Bedrock / Nova Lite | Extração semântica e estruturação | **Bloqueado para inferência na conta** |
| Amazon Comprehend | Segundo serviço de IA alternativo | **Em avaliação** |
| Python / Boto3 | Lógica de negócio e chamadas AWS | **Em uso** |

**Região:** `us-east-2` (Ohio). **Conta de laboratório:** `413981137119`. A conta e os identificadores de recursos não são senhas, mas não publique tokens, chaves ou documentos reais.

## 4. Organização do repositório

Estrutura proposta a partir dos arquivos utilizados nos testes; adicione apenas os componentes que de fato existirem no diretório local:

```text
docflow-ai/
├── app.py                          # Chalice: rota /health e evento S3
├── chalicelib/
│   └── textract_service.py        # Detecção de texto e blocos LINE
├── .chalice/
│   └── config.json                # Configuração do estágio dev (sem credenciais)
├── scripts/
│   ├── test_bedrock.py            # Teste de inferência (bloqueado pela conta)
│   └── test_docflow_analysis.py  # Teste Textract → Bedrock (bloqueado)
├── tests/
│   ├── samples/
│   │   └── solicitacao_001.pdf   # Documento sintético de uma página
│   └── results/                   # Evidências de teste sem dados sensíveis
├── docs/
│   └── arquitetura-docflow-ai.drawio
├── scripts/
│   └── activate.sh                   # Carrega .env, ativa venv e valida login AWS
├── .env                              # Configuração local (NÃO versionar)
├── .gitignore
└── README.md
```

**Importante:** a pasta `.chalice/deployed/` representa o estado local do deploy e deve ficar fora do versionamento. A pasta `.chalice/config.json` pode ser versionada após revisão para garantir ausência de segredos.

## 5. Pré-requisitos e configuração inicial (atualizado em 30/11/2026)

- Linux com Bash, Python 3.10, AWS CLI v2, Chalice 1.34.0 e Boto3.
- Ambiente virtual em `~/data-science/academic/unifor/venv310` (caminho utilizado neste laboratório).
- Perfil AWS CLI `unifor-dev` cadastrado para o IAM `unifor-chalice-dev`.
- Permissões IAM, bucket S3 `unifor-docflow-ai-413981137119` e role Lambda `unifor-docflow-lambda-execution` preexistentes.
- Região AWS `us-east-2` (Ohio).

### 5.1. Configuração local `.env`

Crie um arquivo **local** `.env` na raiz do projeto:

```dotenv
AWS_PROFILE=unifor-dev
AWS_DEFAULT_REGION=us-east-2
AWS_REGION=us-east-2
CHALICE_STAGE=dev
DOCFLOW_BUCKET=unifor-docflow-ai-413981137119
```

**Não inclua** `AWS_PASSWORD`, chaves de acesso ou tokens no `.env`. O `aws login` utiliza autenticação interativa e credenciais temporárias gerenciadas pela AWS CLI. Garanta que `.env` permaneça no `.gitignore` e restrinja suas permissões:

```bash
git check-ignore .env
chmod 600 .env
```

A configuração versionada `.chalice/config.json` já define o bucket como variável de ambiente **da Lambda** e a role de execução. O `.env` é somente para o terminal local: Chalice não lê esse arquivo automaticamente.

### 5.2. Ativação automatizada do ambiente

O repositório inclui `scripts/activate.sh` (commit `089a773`, publicado em 30/11/2026). **Execute com `source`**, não com `bash`, para preservar as variáveis de ambiente e o Python virtual no terminal atual:

```bash
cd ~/data-science/academic/unifor/chalice/docflow-ai
source scripts/activate.sh
```

O script:

1. Carrega as variáveis definidas no `.env`.
2. Define `AWS_PROFILE`, `AWS_REGION`, `AWS_DEFAULT_REGION` e `CHALICE_STAGE`.
3. Remove eventuais credenciais AWS estáticas exportadas no shell, para priorizar o perfil.
4. Ativa o ambiente virtual `venv310`.
5. Testa a identidade AWS com `aws sts get-caller-identity`.
6. Se a sessão não estiver válida, executa `aws login --profile unifor-dev` e, se necessário, tenta `--remote`.
7. Valida novamente a identidade; se falhar, interrompe a ativação com erro.

**Atenção:** o login pode exigir navegador e MFA. A automação reduz etapas, mas não garante autenticação sem interação, rede ou autorizações corretas.

### 5.3. Verificações rápidas da sessão e do projeto

```bash
aws sts get-caller-identity
aws s3api head-bucket --bucket "$DOCFLOW_BUCKET"
chalice --version
python -c "import boto3; print('Boto3 OK')"
cat .chalice/config.json
```

**Validação real em 30/11/2026:** a AWS CLI retornou a identidade `arn:aws:iam::413981137119:user/unifor-chalice-dev`; o bucket respondeu na região `us-east-2`; Chalice informou `1.34.0`, Python `3.10.12` e o import de Boto3 funcionou. O comando inicialmente digitado como `chalice --versionn` foi corrigido para `chalice --version`.

## 6. Implantar e verificar o pipeline

Com o ambiente já ativado por `source scripts/activate.sh`:

```bash
chalice deploy --stage "$CHALICE_STAGE"
```

**Redeploy validado em 30/11/2026:** foram atualizadas as Lambdas `docflow-ai-dev-process_document` (evento S3) e `docflow-ai-dev` (API); a notificação de eventos S3 e a REST API também foram reconfiguradas. URL do estágio de desenvolvimento:

```text
https://ymb6r7zv8a.execute-api.us-east-2.amazonaws.com/api/
```

### 6.1. Verificar saúde da API

```bash
curl -i https://ymb6r7zv8a.execute-api.us-east-2.amazonaws.com/api/health
```

**Resultado de 30/11/2026:** `HTTP/2 200` com `{"status":"ok"}`.

### 6.2. Testar upload e processamento do documento sintético

```bash
aws s3 cp tests/samples/solicitacao_001.pdf \
  "s3://$DOCFLOW_BUCKET/uploads/solicitacao_001.pdf"

aws s3api head-object \
  --bucket "$DOCFLOW_BUCKET" \
  --key results/solicitacao_001.json \
  --query '{LastModified:LastModified,Size:ContentLength}'

chalice logs --name process_document --stage "$CHALICE_STAGE"

aws s3 cp \
  "s3://$DOCFLOW_BUCKET/results/solicitacao_001.json" \
  - | python -m json.tool
```

**Observação:** os eventos S3 são assíncronos; o JSON pode demorar a ser gravado. Caso o objeto já exista, o comando `aws s3 cp ... -` pode devolver um **resultado de teste anterior**. Compare o `LastModified` do objeto com o horário do upload e os logs da Lambda antes de afirmar que houve um novo processamento. A execução inicial em 24/11 já havia comprovado o pipeline de ponta a ponta.

### 6.3. Validar estrutura do JSON

```bash
aws s3 cp \
  "s3://$DOCFLOW_BUCKET/results/solicitacao_001.json" \
  /tmp/docflow-solicitacao-001.json

python - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/docflow-solicitacao-001.json')
data = json.loads(p.read_text(encoding='utf-8'))
assert data['source'] == 'uploads/solicitacao_001.pdf'
assert len(data['lines']) == 10
assert all('confidence' in line and 'text' in line for line in data['lines'])
print('Estrutura JSON OK | linhas:', len(data['lines']))
PY
```

## 7. Caso de teste e evidência obtida

O arquivo `tests/samples/solicitacao_001.pdf` foi gerado sinteticamente com ReportLab. Não contém informações pessoais ou financeiras reais. Possui **uma página**, respeitando a limitação do teste síncrono utilizado com `DetectDocumentText`.

Conteúdo esperado:

```text
SOLICITACAO DE AQUISICAO N. 001/2026
Unidade solicitante: Coordenadoria de Tecnologia
Data: 23/11/2026
Objeto: Aquisicao de notebooks
Quantidade: 5 unidades
Valor unitario: R$ 4.500,00
Valor total: R$ 22.500,00
Prazo de entrega: 30 dias
Justificativa:
Renovacao dos equipamentos utilizados pela equipe.
```

**Resultado observado no JSON gerado pela Lambda:** 10 blocos `LINE`, com os dez textos coincidentes com o documento de referência, sem divergências textuais observadas. Cada linha contém `text`, `confidence` e `page`; o arquivo contém também `source` e `text` concatenado. A confiança do serviço é uma estimativa interna, não uma medida independente de acurácia.

O menor score observado foi o de `Valor unitario: R$ 4.500,00`, aproximadamente **97,32%**. Os valores e a quantidade foram reconhecidos corretamente neste caso.

O teste **não** demonstra ainda extração estruturada de campos por LLM, classificação de documentos ou validação aritmética executada em nuvem.

## 8. Impedimento atual: acesso ao Amazon Bedrock

O usuário IAM `unifor-chalice-dev` conseguiu:

- `ListFoundationModels`;
- `ListInferenceProfiles`;
- `GetInferenceProfile` do perfil `us.amazon.nova-lite-v1:0`;
- `GetFoundationModelAvailability` para três modelos Nova.

O perfil Nova Lite consultado foi:

```text
arn:aws:bedrock:us-east-2:413981137119:inference-profile/us.amazon.nova-lite-v1:0
```

As regiões de modelos base retornadas foram `us-east-1`, `us-west-2` e `us-east-2`.

**Última disponibilidade confirmada (24/11/2026; verificar novamente ao retomar):**

| Modelo | Authorization | Entitlement | Agreement | Region |
|---|---|---|---|---|
| `amazon.nova-lite-v1:0` | `NOT_AUTHORIZED` | `AVAILABLE` | `AVAILABLE` | `AVAILABLE` |
| `amazon.nova-micro-v1:0` | `NOT_AUTHORIZED` | `AVAILABLE` | `AVAILABLE` | `AVAILABLE` |
| `amazon.nova-2-lite-v1:0` | `NOT_AUTHORIZED` | `AVAILABLE` | `AVAILABLE` | `AVAILABLE` |

A operação `bedrock-runtime:Converse` falhou nos scripts de teste com:

```text
ValidationException: Error 002: Access to Bedrock models is not allowed for this account
```

O diagnóstico automatizado do suporte AWS não ofereceu solução conclusiva; o problema foi encaminhado ao suporte. **Em 30/11/2026 não há evidência de liberação**. Não descrever a integração como funcional antes de concluir um teste real de inferência.

### 8.1. Diagnosticar autorização do Bedrock após retomar o projeto

Execute no terminal com o ambiente ativado:

```bash
for MODEL in amazon.nova-lite-v1:0 amazon.nova-micro-v1:0 amazon.nova-2-lite-v1:0; do
  echo "=== $MODEL ==="
  aws bedrock get-foundation-model-availability \
    --model-id "$MODEL" \
    --region "$AWS_REGION" \
    --query '{model:modelId,authorization:authorizationStatus,entitlement:entitlementAvailability,agreement:agreementAvailability.status,region:regionAvailability}'
done
```

Interpretação:

- `authorization: NOT_AUTHORIZED`: não executar testes repetitivos de inferência; registrar o retorno e acompanhar o suporte AWS.
- `authorization: AUTHORIZED`: conferir a permissão de inferência para o usuário local e, depois, **executar teste de inferência real** antes de considerar Bedrock liberado.
- `AccessDeniedException`: revisar permissão IAM para consultar a disponibilidade; isso não informa a autorização do modelo.

O perfil de inferência usado nos testes de Nova Lite é `us.amazon.nova-lite-v1:0`. Após retornar `AUTHORIZED`, execute o script local abaixo (ele gera cobrança de inferência):

```bash
python scripts/test_bedrock.py
```

**Resultado esperado:** o script retorna uma resposta do modelo sem `ValidationException`; só então avançar para `scripts/test_docflow_analysis.py` e integrar `chalicelib/bedrock_service.py` à Lambda. A existência de um perfil `ACTIVE` ou da listagem de modelos não garante autorização de inferência.

Documentação oficial: [AWS — Request access to models](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html) e [GetFoundationModelAvailability](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_GetFoundationModelAvailability.html).

## 9. Segurança, limites e próximos passos

- **IAM:** separar a identidade de desenvolvimento (`unifor-chalice-dev`) da role de execução (`unifor-docflow-lambda-execution`); limitar recursos e ações.
- **Privacidade:** publicar apenas documentos sintéticos e saídas sem informações sensíveis. Um documento real utilizado inicialmente nos testes foi substituído por uma amostra sintética; não incluir o original no Git.
- **Limitação:** o fluxo atual usa Textract síncrono para documento PDF de uma página. Documentos PDF maiores exigem um fluxo assíncrono apropriado.
- **Idempotência:** atualmente o JSON é gravado por nome-base; arquivos com nomes iguais podem sobrescrever resultados. Avaliar chave única/versão, repetição de eventos e tratamento de falhas.
- **Custos:** AWS S3, Lambda, Textract e eventuais serviços adicionais podem gerar cobrança; revisar orçamento e evitar uploads repetitivos sem necessidade.
- **Testabilidade:** adicionar testes automatizados para extração, tipos, totais e tratamento de erros; comparar saída com um *gold standard* sintético.

### Roadmap

- [x] Criar bucket S3 e permissões do laboratório.
- [x] Validar Textract diretamente via AWS CLI.
- [x] Publicar Chalice com Lambda acionada pelo evento `ObjectCreated`.
- [x] Validar gravação automática do JSON em `results/`.
- [x] Consultar catálogo, perfil e disponibilidade de modelos Bedrock.
- [x] Automatizar inicialização local com `scripts/activate.sh` e `.env` privado.
- [x] Validar redeploy Chalice e `HTTP 200` no `/health` em 30/11/2026.
- [ ] Revalidar autorização Bedrock depois do contato com suporte AWS (última evidência: `NOT_AUTHORIZED` em 24/11).
- [ ] Resolver a autorização do modelo Bedrock **ou** validar Comprehend como segundo serviço.
- [ ] Implementar extração de campos e conferência determinística.
- [ ] Criar endpoint REST de consulta ao resultado processado.
- [ ] Adicionar testes automatizados e evidências de execução do segundo serviço de IA.
- [ ] Finalizar documentação, arquitetura e vídeo demonstrativo.

## 10. Referências

- [AWS Chalice](https://aws.github.io/chalice/)
- [Amazon S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Amazon Textract — DetectDocumentText](https://docs.aws.amazon.com/textract/latest/dg/API_DetectDocumentText.html)
- [Amazon Bedrock — GetFoundationModelAvailability](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_GetFoundationModelAvailability.html)
- [Amazon Bedrock — Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference-call.html)

---

**Nota de integridade acadêmica:** resultados apresentados como “validados” são os observados nos testes realizados. Componentes previstos e testes bloqueados permanecem explicitamente identificados.
