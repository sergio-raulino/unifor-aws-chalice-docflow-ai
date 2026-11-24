import json
import boto3

MODEL_ID = "us.amazon.nova-lite-v1:0"

with open("/tmp/docflow-textract.json", encoding="utf-8") as f:
    textract_result = json.load(f)

document_text = "\n".join(
    block["Text"]
    for block in textract_result["Blocks"]
    if block["BlockType"] == "LINE"
)

session = boto3.Session(
    profile_name="unifor-dev",
    region_name="us-east-2"
)

bedrock = session.client("bedrock-runtime")

prompt = f"""
Analise o documento abaixo.

Extraia os seguintes campos:
- tipo_documento
- numero
- unidade_solicitante
- data
- objeto
- quantidade
- valor_unitario
- valor_total
- prazo_entrega_dias
- resumo

Retorne exclusivamente um JSON válido.

Regras:
- Não invente informações ausentes.
- Utilize null para campos não identificados.
- Valores monetários devem ser números.
- Quantidade e prazo devem ser números inteiros.
- O resumo deve ter no máximo 200 caracteres.

Documento:
{document_text}
"""

response = bedrock.converse(
    modelId=MODEL_ID,
    messages=[
        {
            "role": "user",
            "content": [{"text": prompt}]
        }
    ],
    inferenceConfig={
        "maxTokens": 600,
        "temperature": 0
    }
)

answer = "".join(
    part.get("text", "")
    for part in response["output"]["message"]["content"]
)

print(answer)