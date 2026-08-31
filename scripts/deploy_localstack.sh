#!/usr/bin/env zsh
set -euo pipefail

ENDPOINT="${LOCALSTACK_ENDPOINT:-http://localhost:4566}"
REGION="${AWS_DEFAULT_REGION:-us-east-1}"
export AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-test}"
export AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-test}"
export AWS_DEFAULT_REGION="$REGION"

aws_local() {
  aws --endpoint-url="$ENDPOINT" "$@"
}

printf 'Waiting for LocalStack at %s...\n' "$ENDPOINT"
until curl -fsS "$ENDPOINT/_localstack/health" >/dev/null 2>&1; do
  sleep 1
done

rm -rf .build
mkdir -p .build
for stage in A B C; do
  zip -q -j ".build/lambda_${stage}.zip" src/handlers.py
  aws_local lambda delete-function --function-name "workflow-lambda-${stage}" >/dev/null 2>&1 || true
  handler="lambda_${stage:l}_handler"
  aws_local lambda create-function \
    --function-name "workflow-lambda-${stage}" \
    --runtime python3.12 \
    --handler "handlers.${handler}" \
    --role arn:aws:iam::000000000000:role/lambda-execution-role \
    --zip-file "fileb://.build/lambda_${stage}.zip" >/dev/null
done

A_ARN="arn:aws:lambda:${REGION}:000000000000:function:workflow-lambda-A"
B_ARN="arn:aws:lambda:${REGION}:000000000000:function:workflow-lambda-B"
C_ARN="arn:aws:lambda:${REGION}:000000000000:function:workflow-lambda-C"
sed -e "s#\${LAMBDA_A_ARN}#$A_ARN#g" -e "s#\${LAMBDA_B_ARN}#$B_ARN#g" -e "s#\${LAMBDA_C_ARN}#$C_ARN#g" infra/state_machine.asl.json > .build/state_machine.json

aws_local stepfunctions delete-state-machine --state-machine-arn "arn:aws:states:${REGION}:000000000000:stateMachine:adaptive-chaos-workflow" >/dev/null 2>&1 || true
aws_local stepfunctions create-state-machine \
  --name adaptive-chaos-workflow \
  --definition "file://.build/state_machine.json" \
  --role-arn arn:aws:iam::000000000000:role/stepfunctions-execution-role >/dev/null

printf 'Deployed workflow successfully.\n'
