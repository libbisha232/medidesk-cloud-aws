#!/usr/bin/env bash
set -euo pipefail

# MediDesk Cloud — LocalStack (S3, Lambda, IAM, EC2, Logs) & PostgreSQL setup script
# Saves full verification output to simulation_output.txt for submission.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_FILE="${ROOT_DIR}/simulation_output.txt"

# Load .env if present (never submit .env or auth tokens)
if [[ -f "${ROOT_DIR}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${ROOT_DIR}/.env"
  set +a
fi

export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-1}"
export AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-test}"
export AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-test}"

ENDPOINT="${LOCALSTACK_ENDPOINT:-http://localhost:4566}"
BUCKET="${S3_BUCKET_NAME:-medidesk-clinic-files-local}"
LAMBDA_NAME="${LAMBDA_FUNCTION_NAME:-medidesk-upload-processor}"
PG_HOST="${POSTGRES_HOST:-127.0.0.1}"
PG_PORT="${POSTGRES_PORT:-5432}"
PG_DB="${POSTGRES_DB:-medidesk_clinic}"
PG_USER="${POSTGRES_USER:-clinic_admin}"

AWS_CMD="aws --endpoint-url=${ENDPOINT} --region=${AWS_DEFAULT_REGION}"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "ERROR: Required command '$1' is not installed." >&2
    exit 1
  fi
}

require_cmd aws
require_cmd curl
require_cmd docker

main() {
  echo "=========================================="
  echo "MediDesk Cloud — LocalStack Setup & Test"
  echo "Timestamp: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  echo "Endpoint:  ${ENDPOINT}"
  echo "Region:    ${AWS_DEFAULT_REGION}"
  echo "=========================================="

  echo ""
  echo "[1/7] Waiting for LocalStack health endpoint..."
  for i in $(seq 1 30); do
    if curl -sf "${ENDPOINT}/_localstack/health" | grep -q '"s3"'; then
      echo "LocalStack is ready."
      break
    fi
    if [[ "$i" -eq 30 ]]; then
      echo "ERROR: LocalStack did not become ready in time." >&2
      exit 1
    fi
    sleep 2
  done

  echo ""
  echo "[2/7] Checking PostgreSQL container & schema..."
  docker exec medidesk-postgres psql -U "${PG_USER}" -d "${PG_DB}" -c "\dt"

  echo ""
  echo "[3/7] Creating S3 bucket '${BUCKET}' and enabling Block Public Access..."
  if ! ${AWS_CMD} s3api head-bucket --bucket "${BUCKET}" 2>/dev/null; then
    if [[ "${AWS_DEFAULT_REGION}" == "us-east-1" ]]; then
      ${AWS_CMD} s3api create-bucket --bucket "${BUCKET}"
    else
      ${AWS_CMD} s3api create-bucket \
        --bucket "${BUCKET}" \
        --create-bucket-configuration LocationConstraint="${AWS_DEFAULT_REGION}"
    fi
  else
    echo "Bucket '${BUCKET}' already exists."
  fi

  ${AWS_CMD} s3api put-public-access-block \
    --bucket "${BUCKET}" \
    --public-access-block-configuration \
      "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

  echo ""
  echo "[4/7] Creating least-privilege IAM roles (EC2 API role & Lambda role)..."
  LAMBDA_TRUST='{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Principal": {"Service": "lambda.amazonaws.com"},
        "Action": "sts:AssumeRole"
      }
    ]
  }'
  EC2_TRUST='{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Principal": {"Service": "ec2.amazonaws.com"},
        "Action": "sts:AssumeRole"
      }
    ]
  }'

  ${AWS_CMD} iam create-role \
    --role-name medidesk-lambda-role \
    --assume-role-policy-document "${LAMBDA_TRUST}" >/dev/null 2>&1 || true

  ${AWS_CMD} iam create-role \
    --role-name medidesk-ec2-api-role \
    --assume-role-policy-document "${EC2_TRUST}" >/dev/null 2>&1 || true

  BUCKET_RW_POLICY=$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::${BUCKET}",
        "arn:aws:s3:::${BUCKET}/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "*"
    }
  ]
}
EOF
)

  ${AWS_CMD} iam put-role-policy \
    --role-name medidesk-lambda-role \
    --policy-name medidesk-lambda-s3-logs \
    --policy-document "${BUCKET_RW_POLICY}"

  ${AWS_CMD} iam put-role-policy \
    --role-name medidesk-ec2-api-role \
    --policy-name medidesk-ec2-s3-rw \
    --policy-document "${BUCKET_RW_POLICY}"

  LAMBDA_ROLE_ARN="$(${AWS_CMD} iam get-role --role-name medidesk-lambda-role --query 'Role.Arn' --output text)"
  echo "IAM Roles configured:"
  ${AWS_CMD} iam list-roles --query 'Roles[].RoleName' --output table

  echo ""
  echo "[5/7] Packaging and deploying Lambda function '${LAMBDA_NAME}'..."
    ZIP_PATH="${ROOT_DIR}/lambda/process_upload.zip"
  rm -f "${ZIP_PATH}"
    if command -v zip >/dev/null 2>&1; then
      (cd "${ROOT_DIR}/lambda/process_upload" && zip -q -r "${ZIP_PATH}" handler.py)
    elif command -v cygpath >/dev/null 2>&1 && command -v powershell.exe >/dev/null 2>&1; then
      WIN_SOURCE="$(cygpath -w "${ROOT_DIR}/lambda/process_upload/handler.py")"
      WIN_ZIP="$(cygpath -w "${ZIP_PATH}")"
      powershell.exe -NoProfile -Command \
        "Remove-Item -LiteralPath '${WIN_ZIP}' -Force -ErrorAction SilentlyContinue; Compress-Archive -LiteralPath '${WIN_SOURCE}' -DestinationPath '${WIN_ZIP}' -Force"
    else
      echo "ERROR: No zip utility or PowerShell Compress-Archive fallback is available." >&2
      exit 1
    fi

    if command -v cygpath >/dev/null 2>&1; then
      ZIP_PATH="$(cygpath -w "${ZIP_PATH}")"
    fi

  if ${AWS_CMD} lambda get-function --function-name "${LAMBDA_NAME}" >/dev/null 2>&1; then
    ${AWS_CMD} lambda update-function-code \
      --function-name "${LAMBDA_NAME}" \
      --zip-file "fileb://${ZIP_PATH}" >/dev/null
  else
    ${AWS_CMD} lambda create-function \
      --function-name "${LAMBDA_NAME}" \
      --runtime python3.11 \
      --handler handler.lambda_handler \
      --role "${LAMBDA_ROLE_ARN}" \
      --zip-file "fileb://${ZIP_PATH}" \
      --timeout 15 \
      --environment "Variables={OUTPUT_PREFIX=processed/,AWS_ENDPOINT_URL=http://localstack:4566}" >/dev/null
  fi

  ${AWS_CMD} lambda wait function-active-v2 --function-name "${LAMBDA_NAME}" || true
  LAMBDA_ARN="$(${AWS_CMD} lambda get-function --function-name "${LAMBDA_NAME}" --query 'Configuration.FunctionArn' --output text)"
  echo "Lambda ARN: ${LAMBDA_ARN}"

  echo ""
  echo "[6/7] Configuring S3 -> Lambda event notification (prefix: 'uploads/')..."
  ${AWS_CMD} lambda add-permission \
    --function-name "${LAMBDA_NAME}" \
    --statement-id s3-upload-trigger \
    --action lambda:InvokeFunction \
    --principal s3.amazonaws.com \
    --source-arn "arn:aws:s3:::${BUCKET}" >/dev/null 2>&1 || true

  NOTIFICATION_CFG=$(cat <<EOF
{
  "LambdaFunctionConfigurations": [
    {
      "LambdaFunctionArn": "${LAMBDA_ARN}",
      "Events": ["s3:ObjectCreated:*"],
      "Filter": {
        "Key": {
          "FilterRules": [
            {"Name": "prefix", "Value": "uploads/"}
          ]
        }
      }
    }
  ]
}
EOF
)
  ${AWS_CMD} s3api put-bucket-notification-configuration \
    --bucket "${BUCKET}" \
    --notification-configuration "${NOTIFICATION_CFG}"

  echo ""
  echo "[7/7] Running end-to-end smoke test (S3 upload -> Lambda receipt -> CloudWatch logs)..."
  TEST_FILE="$(mktemp)"
  echo "Sample lab report payload for MediDesk Cloud smoke test" > "${TEST_FILE}"
  ${AWS_CMD} s3 cp "${TEST_FILE}" "s3://${BUCKET}/uploads/smoke_test_lab_report.txt"
  rm -f "${TEST_FILE}"

  sleep 3
  echo "S3 Bucket contents:"
  ${AWS_CMD} s3 ls "s3://${BUCKET}/" --recursive

  echo ""
  echo "Presigned URL test (valid 5 min):"
  ${AWS_CMD} s3 presign "s3://${BUCKET}/uploads/smoke_test_lab_report.txt" --expires-in 300

  echo ""
  echo "CloudWatch log groups:"
  ${AWS_CMD} logs describe-log-groups --query 'logGroups[].logGroupName' --output table || true

  echo ""
  echo "Setup complete. Output saved to: ${LOG_FILE}"
}

main 2>&1 | tee "${LOG_FILE}"
