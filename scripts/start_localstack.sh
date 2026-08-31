#!/usr/bin/env zsh
set -euo pipefail
docker compose up -d localstack
printf 'LocalStack started at http://localhost:4566\n'
