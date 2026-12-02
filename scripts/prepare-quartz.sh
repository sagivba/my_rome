#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME="$ROOT/.quartz-runtime"
NODE_VERSION="$(node --version 2>/dev/null || true)"
if [[ "$NODE_VERSION" != v24.* ]]; then
  printf 'Node.js 24 LTS is required (tested with %s, found %s).\n' \
    "$(cat "$ROOT/.node-version")" "${NODE_VERSION:-none}" >&2
  exit 1
fi
PIN_FILE="$ROOT/QUARTZ_VERSION"
[[ -f "$PIN_FILE" ]] || { echo "Missing QUARTZ_VERSION file" >&2; exit 1; }
PINNED_QUARTZ_VERSION="$(tr -d '\r\n' < "$PIN_FILE")"
QUARTZ_VERSION="${QUARTZ_VERSION:-$PINNED_QUARTZ_VERSION}"
if [[ ! "$QUARTZ_VERSION" =~ ^v5\.[0-9]+\.[0-9]+$ ]]; then
  echo "Expected an exact Quartz 5 release tag; got $QUARTZ_VERSION" >&2
  exit 1
fi
node "$ROOT/scripts/site-config.mjs"
VERSION_FILE="$RUNTIME/.template-quartz-version"

needs_clone=0
if [[ ! -d "$RUNTIME/.git" ]]; then
  needs_clone=1
elif [[ ! -f "$VERSION_FILE" ]] || [[ "$(cat "$VERSION_FILE")" != "$QUARTZ_VERSION" ]]; then
  needs_clone=1
fi

if [[ "$needs_clone" == "1" ]]; then
  rm -rf "$RUNTIME"
  git clone --depth 1 --branch "$QUARTZ_VERSION" https://github.com/jackyzha0/quartz.git "$RUNTIME"
  printf '%s\n' "$QUARTZ_VERSION" > "$VERSION_FILE"
fi

cp -R "$ROOT/quartz-overrides/." "$RUNTIME/"

python3 "$ROOT/scripts/stage-quartz-content.py"

if [[ ! -d "$RUNTIME/node_modules" ]]; then
  (cd "$RUNTIME" && npm ci)
fi
node "$ROOT/scripts/site-config.mjs" "$RUNTIME"
(cd "$RUNTIME" && node quartz/bootstrap-cli.mjs plugin install)

echo "Quartz runtime ready: $RUNTIME ($QUARTZ_VERSION)"
