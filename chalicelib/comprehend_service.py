
import boto3

comprehend = boto3.client("comprehend")


def analyze_text(text):
    if not text or not text.strip():
        raise ValueError("Texto vazio para análise.")

    entities_response = comprehend.detect_entities(
        Text=text,
        LanguageCode="pt"
    )

    phrases_response = comprehend.detect_key_phrases(
        Text=text,
        LanguageCode="pt"
    )

    return {
        "language": "pt",
        "entities": entities_response["Entities"],
        "key_phrases": phrases_response["KeyPhrases"]
    }
