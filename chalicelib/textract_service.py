import boto3

textract = boto3.client("textract")


def extract_text(bucket, key):
    response = textract.detect_document_text(
        Document={
            "S3Object": {
                "Bucket": bucket,
                "Name": key
            }
        }
    )

    lines = [
        {
            "text": block["Text"],
            "confidence": block["Confidence"],
            "page": block.get("Page", 1)
        }
        for block in response["Blocks"]
        if block["BlockType"] == "LINE"
    ]

    return {
        "source": key,
        "lines": lines,
        "text": "\n".join(
            line["text"] for line in lines
        )
    }