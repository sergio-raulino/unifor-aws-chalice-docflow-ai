# DocFlow AI — Objetivo de negócio e hipótese de valor

## Resumo executivo

O DocFlow AI é uma **prova de conceito (PoC) de pré-validação inteligente de solicitações administrativas de aquisição**. Seu objetivo não é converter PDFs em JSON como finalidade isolada, mas **reduzir a necessidade de transcrição e triagem manual**, transformando conteúdo documental em dados estruturados que podem ser consultados por sistemas corporativos e usados para indicar situações que exigem revisão humana.

## Problema de negócio

Uma área de compras ou administração recebe solicitações em PDF e precisa identificar número, data, unidade solicitante, objeto, quantidade, valor unitário, valor total e prazo de entrega. A leitura e redigitação manuais podem consumir tempo, criar inconsistências e atrasar a triagem de documentos.

## Objetivo geral

**Demonstrar a viabilidade técnica e operacional de uma arquitetura serverless na AWS para receber documentos administrativos, extrair seu conteúdo com IA, identificar entidades e frases relevantes, estruturar campos de negócio e executar pré-validação determinística, disponibilizando resultados por API autenticada.**

## Resultados de negócio esperados (hipóteses; não comprovados nesta versão)

- Redução do esforço humano de digitação e conferência inicial.
- Triagem de solicitações potencialmente inconsistentes para análise humana.
- Menor tempo até disponibilização de dados estruturados para outro sistema.
- Rastreabilidade dos resultados: texto OCR, entidades semânticas, regras aplicadas e status.

## Escopo da solução v0.2.0

1. Upload de PDF em `s3://<bucket>/uploads/`.
2. Evento S3 `ObjectCreated` aciona a Lambda `docflow-ai-dev-process_document`, desenvolvida com Chalice.
3. **Amazon Textract** executa OCR; **Amazon Comprehend** executa `DetectEntities` e `DetectKeyPhrases` em português.
4. `chalicelib/document_validator.py` extrai campos rotulados e verifica quantidade × valor unitário = valor total com `Decimal`.
5. Lambda grava o JSON enriquecido no S3 em `results/`.
6. API Gateway + Lambda REST publica `GET /documents/{document_id}`, autenticado por IAM/SigV4.
7. A suíte `pytest` cobre, localmente, documento válido, valor inconsistente e campo ausente.

**Limitação:** extração estruturada por rótulos conhecidos; não é um classificador universal de documentos, não substitui o juízo administrativo e não usa agente generativo. Bedrock permanece fora do pipeline operacional devido ao bloqueio de inferência observado na conta.

## Critérios de sucesso do experimento com 12 PDFs

- **Completude de execução:** número de resultados gerados no S3 dividido pelos 12 PDFs enviados.
- **Conformidade de resultado:** status retornado (`valid` / `review_required`) comparado ao gabarito de cada PDF.
- **Correção das regras:** 7 documentos válidos, 3 com valor inconsistente e 2 com campo ausente.
- **Latência observada por arquivo:** tempo entre a conclusão do upload via CLI e o primeiro momento em que a API S3 reporta o JSON como disponível; inclui detecção por sondagem e não representa a duração exata da Lambda.
- **Tempo total do lote:** do início da submissão até a disponibilidade dos 12 resultados.
- **Vazão observada:** documentos com resultado disponível por minuto, na janela de teste.
- **Produtividade humana:** tempo medido de conferência/transcrição de documentos equivalentes, em amostra representativa; qualquer extrapolação deverá ser identificada como estimativa.

## Como interpretar o desempenho

Não use o tempo de execução de testes unitários (`3 passed in 0.02s`) como desempenho do pipeline AWS. Não compare automaticamente tempo de lote concorrente com tempo humano por documento sem distinguir volume, escopo de trabalho e qualidade. **Sem medição manual, não afirme percentual de redução de tempo ou produtividade.** O benchmark proposto mede tempo até disponibilidade do JSON, não custo nem duração interna de cada chamada Textract/Comprehend.

## Segurança e privacidade

A massa é inteiramente sintética, sem dados pessoais reais. A API é autenticada por IAM e as políticas estão documentadas em `docs/iam/`. Em ambiente empresarial, seriam necessários controles adicionais de retenção, auditoria, proteção de dados pessoais e classificação documental.

## Evoluções futuras

- Novos layouts e tipos documentais com métricas de qualidade por campo.
- Validação e revisão humana dos casos sinalizados.
- Painel de triagem, observabilidade e custo por documento.
- Opcionalmente IA generativa, condicionada à autorização do serviço e a requisitos de negócio.
