#!/bin/bash
# Deploys the one stack of the scenario. aws-bench uploads this folder to /deploy and writes the PRIMARY profile.
# A rerun after a partial failure or a reset updates the same stack, so the script is idempotent.
set -euo pipefail

aws cloudformation deploy \
    --profile PRIMARY \
    --region us-west-2 \
    --stack-name env-lifecycle-smoke-Marker-us-west-2 \
    --template-file /deploy/stack.yaml \
    --capabilities CAPABILITY_NAMED_IAM \
    --no-fail-on-empty-changeset
