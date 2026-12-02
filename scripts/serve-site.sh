#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash "$ROOT/scripts/prepare-quartz.sh"
cd "$ROOT/.quartz-runtime"
node quartz/bootstrap-cli.mjs build --serve "$@"
