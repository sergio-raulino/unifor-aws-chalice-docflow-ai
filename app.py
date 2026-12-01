import os
import re
import json
import boto3

from chalice import Chalice
from chalice import IAMAuthorizer, Response
from botocore.exceptions import ClientError

from chalicelib.textract_service import extract_text
from chalicelib.comprehend_service import analyze_text
from chalicelib.document_validator import extract_document_fields

app = Chalice(app_name="docflow-ai")

s3 = boto3.client("s3")

BUCKET = os.environ["DOCFLOW_BUCKET"]


@app.route("/health")
def health():
    return {"status": "ok"}


@app.route(
    "/documents/{document_id}",
    methods=["GET"],
    authorizer=IAMAuthorizer(),
)

def get_document(document_id):
    # Impede caminhos arbitrários e acesso a outras áreas do bucket.
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", document_id):
        return Response(
            body={"error": "Identificador de documento invalido"},
            status_code=400,
        )

    key = f"results/{document_id}.json"

    try:
        response = s3.get_object(
            Bucket=BUCKET,
            Key=key,
        )

        result = json.loads(response["Body"].read())

        return {
            "document_id": document_id,
            "result": result,
        }

    except ClientError as exc:
        code = exc.response["Error"]["Code"]

        if code in ("NoSuchKey", "404", "NotFound"):
            return Response(
                body={"error": "Documento nao encontrado"},
                status_code=404,
            )

        app.log.exception(
            "Erro de acesso ao documento %s",
            document_id
        )

        return Response(
            body={"error": "Erro ao consultar documento"},
            status_code=500,
        )

@app.on_s3_event(
    bucket="unifor-docflow-ai-413981137119",
    events=["s3:ObjectCreated:*"],
    prefix="uploads/"
)
def process_document(event):
    key = event.key

    if not key.lower().endswith(
        (".pdf", ".png", ".jpg", ".jpeg")
    ):
        app.log.info("Arquivo ignorado: %s", key)
        return

    result = extract_text(event.bucket, key)

    result["comprehend"] = analyze_text(result["text"])


    result["analise_estruturada"] = extract_document_fields(
        result["text"]
    )

    result["processing_status"] = "completed"

    result["ai_services"] = [
        "Amazon Textract",
        "Amazon Comprehend"
    ]


    result["processing_status"] = "completed"

    filename = os.path.basename(key).rsplit(".", 1)[0]
    result_key = f"results/{filename}.json"

    s3.put_object(
        Bucket=BUCKET,
        Key=result_key,
        Body=json.dumps(
            result,
            ensure_ascii=False
        ).encode("utf-8"),
        ContentType="application/json"
    )

    app.log.info("Resultado salvo: %s", result_key)


# The view function above will return {"hello": "world"}
# whenever you make an HTTP GET request to '/'.
#
# Here are a few more examples:
#
# @app.route('/hello/{name}')
# def hello_name(name):
#    # '/hello/james' -> {"hello": "james"}
#    return {'hello': name}
#
# @app.route('/users', methods=['POST'])
# def create_user():
#     # This is the JSON body the user sent in their POST request.
#     user_as_json = app.current_request.json_body
#     # We'll echo the json body back to the user in a 'user' key.
#     return {'user': user_as_json}
#
# See the README documentation for more examples.
#
