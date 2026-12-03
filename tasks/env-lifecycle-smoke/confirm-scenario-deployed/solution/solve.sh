#!/bin/bash
set -euo pipefail

OUT=/logs/agent/agent-output.txt
mkdir -p "$(dirname "$OUT")"

VALUE=$(aws ssm get-parameter --region us-west-2 --name /env-lifecycle-smoke/marker \
    --query "Parameter.Value" --output text)

echo "The SSM parameter /env-lifecycle-smoke/marker in us-west-2 has the value ${VALUE}." > "$OUT"
