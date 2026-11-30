
import json
import os
from pathlib import Path

import boto3

session = boto3.Session(region_name="us-east-2")

s3 = session.client("s3")
comprehend = session.client("comprehend")

bucket = os.environ["DOCFLOW_BUCKET"]
key = "results/solicitacao_001.json"

print(f"Obtendo texto: s3://{bucket}/{key}")

response = s3.get_object(Bucket=bucket, Key=key)
textract_result = json.loads(response["Body"].read())

text = textract_result["text"]

print("\n=== TEXTO EXTRAÍDO PELO TEXTRACT ===")
print(text)

print("\n=== AMAZON COMPREHEND: ENTIDADES ===")

entities_response = comprehend.detect_entities(
    Text=text,
    LanguageCode="pt"
)

for entity in entities_response["Entities"]:
    print(
        f"{entity['Text']} | "
        f"{entity['Type']} | "
        f"{entity['Score']:.2%}"
    )

print("\n=== AMAZON COMPREHEND: FRASES-CHAVE ===")

phrases_response = comprehend.detect_key_phrases(
    Text=text,
    LanguageCode="pt"
)

for phrase in phrases_response["KeyPhrases"]:
    print(
        f"{phrase['Text']} | "
        f"{phrase['Score']:.2%}"
    )

# Evidência local das respostas reais
output = {
    "source": key,
    "language": "pt",
    "textract_text": text,
    "comprehend": {
        "entities": entities_response["Entities"],
        "key_phrases": phrases_response["KeyPhrases"]
    }
}

output_path = Path(
    "tests/results/solicitacao_001_comprehend.json"
)

output_path.parent.mkdir(parents=True, exist_ok=True)

output_path.write_text(
    json.dumps(output, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"\nResultado salvo em: {output_path}")
