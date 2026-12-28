import json
import logging
import os
import urllib.parse
from datetime import datetime, timezone

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

OUTPUT_PREFIX = os.environ.get("OUTPUT_PREFIX", "processed/")
REGION = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION", "us-east-1"))
ENDPOINT_URL = os.environ.get("LOCALSTACK_ENDPOINT") or os.environ.get("AWS_ENDPOINT_URL")

s3_client = boto3.client(
    "s3",
    region_name=REGION,
    endpoint_url=ENDPOINT_URL,
)


def lambda_handler(event, context):
    """Handle S3 upload events under 'uploads/' and write a receipt under 'processed/'.

    Writing to a different prefix prevents infinite S3 -> Lambda trigger loops.
    """
    logger.info("Received event: %s", json.dumps(event))
    results = []

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        raw_key = record["s3"]["object"]["key"]
        key = urllib.parse.unquote_plus(raw_key)
        size_bytes = record["s3"]["object"].get("size", 0)

        # Safety guard against accidental self-triggering loops
        if key.startswith(OUTPUT_PREFIX):
            logger.info("Skipping already processed key: %s", key)
            continue

        filename = os.path.basename(key)
        receipt = {
            "source_bucket": bucket,
            "source_key": key,
            "filename": filename,
            "size_bytes": size_bytes,
            "status": "processed",
            "notice": f"New clinic file uploaded and queued for review: {filename}",
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }

        output_key = f"{OUTPUT_PREFIX}{filename}.receipt.json"
        s3_client.put_object(
            Bucket=bucket,
            Key=output_key,
            Body=json.dumps(receipt, indent=2).encode("utf-8"),
            ContentType="application/json",
        )

        logger.info("Wrote processing receipt to s3://%s/%s", bucket, output_key)
        results.append(output_key)

    return {
        "statusCode": 200,
        "body": json.dumps({"processed_objects": results}),
    }
