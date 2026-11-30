import os
import json
import boto3

from chalice import Chalice
from chalicelib.textract_service import extract_text
from chalicelib.comprehend_service import analyze_text

app = Chalice(app_name="docflow-ai")

s3 = boto3.client("s3")

BUCKET = os.environ["DOCFLOW_BUCKET"]


@app.route("/health")
def health():
    return {"status": "ok"}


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
    result["processing_status"] = "completed"
    result["ai_services"] = [
        "Amazon Textract",
        "Amazon Comprehend"
    ]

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
