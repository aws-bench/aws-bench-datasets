#!/bin/bash
# Deletes the stack that deploy.sh creates. The framework's own teardown runs after this script.
set -euo pipefail

STACK=env-lifecycle-smoke-Marker-us-west-2
aws cloudformation delete-stack --profile PRIMARY --region us-west-2 --stack-name "$STACK"
aws cloudformation wait stack-delete-complete --profile PRIMARY --region us-west-2 --stack-name "$STACK"
