
import os
import sys
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

document_id = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "solicitacao_001_v3"
)

region = os.environ.get("AWS_REGION", "us-east-2")

url = (
    "https://ymb6r7zv8a.execute-api.us-east-2."
    f"amazonaws.com/api/documents/{document_id}"
)

session = boto3.Session(region_name=region)
credentials = session.get_credentials().get_frozen_credentials()

aws_request = AWSRequest(
    method="GET",
    url=url,
)

SigV4Auth(
    credentials,
    "execute-api",
    region,
).add_auth(aws_request)

request = Request(
    url,
    headers=dict(aws_request.headers.items()),
    method="GET",
)

try:
    with urlopen(request, timeout=30) as response:
        payload = json.loads(response.read())

        print("HTTP:", response.status)
        print(json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ))

except HTTPError as error:
    print("HTTP:", error.code)
    print(error.read().decode("utf-8"))
    sys.exit(1)
