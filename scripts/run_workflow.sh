#!/usr/bin/env zsh
set -euo pipefail

ENDPOINT="${LOCALSTACK_ENDPOINT:-http://localhost:4566}"
REGION="${AWS_DEFAULT_REGION:-us-east-1}"
export AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-test}"
export AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-test}"
export AWS_DEFAULT_REGION="$REGION"
STATE_MACHINE_ARN="arn:aws:states:${REGION}:000000000000:stateMachine:adaptive-chaos-workflow"
if [[ $# -gt 0 ]]; then
  INPUT="$1"
else
  INPUT="{\"request_id\":\"demo-$(date +%s)\",\"fault_type\":\"none\"}"
fi

EXECUTION_ARN=$(aws --endpoint-url="$ENDPOINT" stepfunctions start-execution \
  --state-machine-arn "$STATE_MACHINE_ARN" \
  --input "$INPUT" \
  --query executionArn --output text)
printf 'Execution: %s\n' "$EXECUTION_ARN"

while true; do
  STATUS=$(aws --endpoint-url="$ENDPOINT" stepfunctions describe-execution \
    --execution-arn "$EXECUTION_ARN" --query status --output text)
  printf 'Status: %s\n' "$STATUS"
  [[ "$STATUS" == "RUNNING" ]] || break
  sleep 1
done

aws --endpoint-url="$ENDPOINT" stepfunctions describe-execution --execution-arn "$EXECUTION_ARN"
