import boto3

session = boto3.Session(
    profile_name="unifor-dev",
    region_name="us-east-2"
)

bedrock = session.client("bedrock-runtime")

MODEL_ID = "us.amazon.nova-lite-v1:0"

response = bedrock.converse(
    modelId=MODEL_ID,
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "text": (
                        "Responda em português: "
                        "qual é o resultado de 5 x 4500? "
                        "Retorne somente o número."
                    )
                }
            ]
        }
    ],
    inferenceConfig={
        "maxTokens": 100,
        "temperature": 0
    }
)

for content in response["output"]["message"]["content"]:
    if "text" in content:
        print("Resposta:", content["text"])

print("Modelo:", MODEL_ID)
print("Tokens:", response.get("usage"))