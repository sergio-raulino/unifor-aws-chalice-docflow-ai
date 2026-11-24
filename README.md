# DocFlow AI

**Projeto acadêmico — Sistemas Distribuídos / Computação em Nuvem (UNIFOR, 2026.2)**

Aplicação *serverless*, orientada a eventos, para receber documentos administrativos no Amazon S3, extrair texto via Amazon Textract e armazenar resultados JSON auditáveis. O projeto utiliza **AWS Chalice** para implantar funções AWS Lambda e uma API REST.

> **Estado em 24/11/2026:** o fluxo **S3 → Lambda → Textract → JSON no S3 está implantado e validado em nuvem**. A etapa de interpretação por **Amazon Bedrock** está planejada, mas **não foi integrada nem validada**: a conta retorna `NOT_AUTHORIZED` para os três modelos Amazon Nova testados. **Amazon Comprehend** é uma alternativa em avaliação, não uma integração concluída.

## 1. Objetivos

- Demonstrar computação serverless com AWS Lambda e AWS Chalice.
- Demonstrar um fluxo **orientado a eventos**, disparado automaticamente pelo upload de um documento no S3.
- Extrair texto de PDFs de uma página e imagens compatíveis por meio do Amazon Textract.
- Registrar texto, linhas, páginas e escores de confiança para rastreabilidade.
- Evoluir para interpretação de campos, validação de regras e consulta via API REST.
- Atender ao requisito acadêmico de **pelo menos dois serviços de IA da AWS**; **até esta data, somente o Textract foi executado e comprovado** no DocFlow AI.

## 2. Arquitetura

![Status: fluxo S3/Lambda/Textract implementado; Bedrock planejado](docs/arquitetura-docflow-ai.drawio)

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
├── .gitignore
└── README.md
```

**Importante:** a pasta `.chalice/deployed/` representa o estado local do deploy e deve ficar fora do versionamento. A pasta `.chalice/config.json` pode ser versionada após revisão para garantir ausência de segredos.

## 5. Pré-requisitos

- Python 3.10 e ambiente virtual.
- AWS CLI v2, Chalice, Boto3 e dependências do projeto.
- Perfil AWS CLI `unifor-dev` com autorização IAM para os recursos necessários.
- Bucket S3 e role de execução Lambda já criados na conta AWS.
- Acesso à região `us-east-2`.

Para validar a autenticação:

```bash
aws sts get-caller-identity --profile unifor-dev
```

Se necessário, renove o login:

```bash
aws login --profile unifor-dev
# Caso o login por redirecionamento falhe:
aws login --profile unifor-dev --remote
```

A configuração `.chalice/config.json` utiliza a role previamente criada `unifor-docflow-lambda-execution` e a variável `DOCFLOW_BUCKET`. Não há credenciais embutidas no código.

## 6. Implantar e verificar o fluxo existente

Execute no diretório raiz do projeto, com o ambiente Python ativado:

```bash
export AWS_PROFILE=unifor-dev
export AWS_DEFAULT_REGION=us-east-2
export DOCFLOW_BUCKET=unifor-docflow-ai-413981137119

chalice deploy
```

**Deploy registrado em 24/11/2026:**

- Lambda de eventos: `docflow-ai-dev-process_document`.
- Lambda/API: `docflow-ai-dev`.
- API base: `https://ymb6r7zv8a.execute-api.us-east-2.amazonaws.com/api/`.

Verificação de saúde da API (retorno esperado conforme código: `{"status":"ok"}`):

```bash
curl -i https://ymb6r7zv8a.execute-api.us-east-2.amazonaws.com/api/health
```

Dispare um novo processamento com o arquivo **sintético** de teste:

```bash
aws s3 cp tests/samples/solicitacao_001.pdf \
  "s3://$DOCFLOW_BUCKET/uploads/solicitacao_001.pdf"
```

Consulte os logs da função de evento:

```bash
chalice logs --name process_document
```

> A primeira consulta de logs observada exibiu apenas `INIT_START`; a evidência principal de conclusão foi a **existência e o conteúdo do JSON gravado em `results/`**.

Recupere e valide o JSON:

```bash
aws s3 cp \
  "s3://$DOCFLOW_BUCKET/results/solicitacao_001.json" \
  tests/results/solicitacao_001_lambda.json

python -m json.tool tests/results/solicitacao_001_lambda.json > /dev/null
python - <<'PY'
import json
from pathlib import Path
p = Path('tests/results/solicitacao_001_lambda.json')
data = json.loads(p.read_text(encoding='utf-8'))
print('Linhas:', len(data['lines']))
print('Origem:', data['source'])
for item in data['lines']:
    print(f"{item['confidence']:.2f}% | {item['text']}")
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

**Disponibilidade consultada em 24/11/2026:**

| Modelo | Authorization | Entitlement | Agreement | Region |
|---|---|---|---|---|
| `amazon.nova-lite-v1:0` | `NOT_AUTHORIZED` | `AVAILABLE` | `AVAILABLE` | `AVAILABLE` |
| `amazon.nova-micro-v1:0` | `NOT_AUTHORIZED` | `AVAILABLE` | `AVAILABLE` | `AVAILABLE` |
| `amazon.nova-2-lite-v1:0` | `NOT_AUTHORIZED` | `AVAILABLE` | `AVAILABLE` | `AVAILABLE` |

A operação `bedrock-runtime:Converse` falhou nos scripts de teste com:

```text
ValidationException: Error 002: Access to Bedrock models is not allowed for this account
```

O diagnóstico automatizado do suporte AWS não ofereceu solução conclusiva. **O acesso ao Bedrock ainda não está liberado**, e não se deve descrever essa integração como funcional. Recomenda-se verificar a autorização da conta pelo suporte AWS antes de integrar a chamada à Lambda.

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
