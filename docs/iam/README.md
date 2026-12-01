# IAM — DocFlow AI

**Referência de segurança da versão candidata `v0.2.0` (30/11/2026).** Esta pasta descreve identidades, papéis, permissões e políticas relevantes para o projeto da UNIFOR. Não contém senhas, chaves de acesso, tokens nem material de login. **São modelos de documentação coerentes com a configuração e os testes informados, e não uma exportação verificada diretamente da conta AWS.** Compare com a versão padrão atual de cada política no IAM antes de tratá-las como *as-built*.

## Inventário de identidades

| Identidade | Tipo | Uso | Evidência / situação |
|---|---|---|---|
| `unifor-chalice-dev` | Usuário IAM | Desenvolvimento local com `AWS_PROFILE=unifor-dev` e `aws login` | STS validado em 30/11/2026 |
| `unifor-serverless-developers` | Grupo IAM | Políticas de desenvolvimento, S3, Textract, Comprehend, Bedrock e publicação Chalice | Criado anteriormente; verificar anexos atuais no console |
| `unifor-docflow-lambda-execution` | Role IAM, trust `lambda.amazonaws.com` | Execução das Lambdas de evento e API | Confirmada no `.chalice/config.json` e na consulta das políticas anexadas |
| `docflow-ai-dev-process_document` | Lambda | S3 ObjectCreated → Textract → Comprehend → validação → S3 | Fluxo v3 validado |
| `docflow-ai-dev` | Lambda | GET `/health` e GET `/documents/{document_id}` via API Gateway | HTTP 200 e 404 validados |

**Observação:** os nomes de políticas são identificadores de configuração, não credenciais. ARNs de exemplo contêm a conta de laboratório e o bucket do projeto para permitir conferência; não reutilize em contas de terceiros sem adaptação.

## Matrizes de vínculo e ações

| Política | Anexo documentado | Principal finalidade | Arquivo |
|---|---|---|---|
| `AWSLambdaBasicExecutionRole` (AWS-managed) | Role `unifor-docflow-lambda-execution` — confirmado | Gravar logs no CloudWatch | Gerenciada pela AWS; não copiada |
| `UniforDocFlowLambdaPolicy` | Role `unifor-docflow-lambda-execution` — confirmado | Ler PDFs e resultados, escrever JSON, Textract, prefixo de listagem | [`UniforDocFlowLambdaPolicy.json`](UniforDocFlowLambdaPolicy.json) |
| `UniforDocFlowComprehendAccess` | Usuário via grupo — comprovado por chamadas; role — comprovado pela execução da Lambda | `DetectEntities` e `DetectKeyPhrases` em português | [`UniforDocFlowComprehendAccess.json`](UniforDocFlowComprehendAccess.json) |
| `UniforDocFlowTextractAccess` | Grupo de desenvolvimento — histórico de configuração | Teste Textract direto por CLI | [`UniforDocFlowTextractAccess.json`](UniforDocFlowTextractAccess.json) |
| `UniforDocFlowBedrockReadAccess` | Grupo de desenvolvimento — histórico e chamadas de leitura bem-sucedidas | Inspeção de modelos, perfis e autorização | [`UniforDocFlowBedrockReadAccess.json`](UniforDocFlowBedrockReadAccess.json) |
| `UniforDocFlowBedrockInvokeNovaLite` | Role Lambda — anexo confirmado; **anexo ao grupo não confirmado** | `InvokeModel` para Nova Lite e perfil regional | [`UniforDocFlowBedrockInvokeNovaLite.json`](UniforDocFlowBedrockInvokeNovaLite.json) |
| `UniforDocFlowApiReadAccess` | Grupo de desenvolvimento — configuração pretendida; chamada SigV4 HTTP 200 comprovada | `execute-api:Invoke` somente em GET `/documents/*` | [`UniforDocFlowApiReadAccess.json`](UniforDocFlowApiReadAccess.json) |

### Outras políticas anteriormente usadas (revisão no Console necessária)

- `UniforDocFlowS3Access`: grupo de desenvolvimento, para criação/configuração do bucket, notificações S3, listagem, upload e remoção de arquivos de laboratório. **O JSON efetivo não foi recuperado; não foi reconstruído como se fosse a política original.**
- `UniforChalicePassRole`: acesso restrito a `iam:PassRole` para permitir que o Chalice associe a role às Lambdas; **verificar ARNs e condição `iam:PassedToService` na versão padrão.**
- `SignInLocalDevelopmentAccess`, `AWSLambda_FullAccess`, `AmazonAPIGatewayAdministrator`: relatadas na preparação da conta. Recomendável reduzir permissões amplas depois de estabilizar o laboratório.
- `IAMUserChangePassword`: apareceu no simulador IAM. Não está diretamente ligada ao pipeline.

## Anexo de papéis: mínima confiança necessária

Role de execução esperada: `arn:aws:iam::413981137119:role/unifor-docflow-lambda-execution`; entidade confiável `lambda.amazonaws.com`; permissão gerenciada `AWSLambdaBasicExecutionRole` mais as políticas necessárias ao pipeline. **A política de confiança existente deve ser consultada no IAM antes de qualquer alteração.**

### Fluxo de acesso

1. CLI/Boto3 usam `unifor-chalice-dev` por meio de `aws login` e `AWS_PROFILE=unifor-dev`, nunca a conta root.
2. O usuário de desenvolvimento faz upload do PDF ao prefixo `uploads/` no S3.
3. O evento aciona a Lambda `process_document`, executada com a **role** `unifor-docflow-lambda-execution`.
4. A role utiliza `s3:GetObject`, `textract:DetectDocumentText`, `comprehend:DetectEntities`, `comprehend:DetectKeyPhrases`, `s3:PutObject` e CloudWatch Logs.
5. A API REST protegida por `IAMAuthorizer` exige que **quem chama** tenha `execute-api:Invoke`, enquanto **a Lambda** precisa de `s3:GetObject` no prefixo `results/`.
6. Para um resultado ausente, a role também tem `s3:ListBucket` limitado a `results/*`, permitindo o comportamento HTTP 404, em vez de encobrir a ausência com um 403 do S3 e um 500 da API.

## Bedrock — bloqueio conhecido

A política `UniforDocFlowBedrockInvokeNovaLite` estar anexada à role **não** significa que a conta esteja liberada para inferência. Em 30/11/2026, Nova Lite, Nova Micro e Nova 2 Lite retornaram `authorizationStatus=NOT_AUTHORIZED` e o Playground usando root também retornou `ValidationException / Error 002`. Há um chamado de suporte com estado relatado `Unassigned`. **A versão v0.2.0 usa Textract + Comprehend, não Bedrock.**

## Verificar os anexos e as versões efetivas

Use o **Console IAM administrativo** para abrir cada política, confirmar **Entidades anexadas** e **Versão padrão**. O perfil de desenvolvimento pode receber `AccessDenied` ao tentar inspecionar grupos ou simular políticas; isso não prova ausência de anexação.

Para as ações de leitura que o perfil permitir:

```bash
aws sts get-caller-identity --profile unifor-dev
aws iam list-attached-role-policies \
  --role-name unifor-docflow-lambda-execution \
  --profile unifor-dev --output table
aws lambda get-function-configuration \
  --function-name docflow-ai-dev-process_document \
  --region us-east-2 --profile unifor-dev \
  --query '{Role:Role,State:State}'
```

Com uma identidade administrativa de leitura IAM, obter a **política real, não a cópia documental**, executando:

```bash
POLICY_ARN='arn:aws:iam::413981137119:policy/UniforDocFlowLambdaPolicy'
VERSION=$(aws iam get-policy --policy-arn "$POLICY_ARN" --query 'Policy.DefaultVersionId' --output text)
aws iam get-policy-version --policy-arn "$POLICY_ARN" --version-id "$VERSION" \
  --query 'PolicyVersion.Document' --output json
```

As políticas documentais nesta pasta **não devem ser aplicadas em lote automaticamente**. Algumas dependem do nome de bucket, stage e API ID desta conta, e a política de produção deve continuar seguindo menor privilégio.

## Segurança e auditoria

- Nunca versionar `.env`, arquivos `~/.aws/*`, secrets, chaves privadas, credenciais temporárias, PDFs reais ou logs que revelem tokens.
- Usar perfil de desenvolvimento, autenticação interativa e MFA quando aplicável.
- Revisar se a política `UniforDocFlowApiReadAccess` realmente está anexada ao grupo; a chamada HTTP 200 autenticada comprova o acesso efetivo, não a origem específica da autorização.
- As permissões de grupo para provisionamento do laboratório são diferentes das permissões mínimas de execução das Lambdas.
- Os resultados de S3 e os testes de laboratório demonstram funcionamento; **não comprovam conformidade de segurança de uma implantação de produção**.
