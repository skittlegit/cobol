#!/usr/bin/env bash
# Fetch the third-party COBOL corpora into data/corpora/ (never committed).
# Each checkout must be at its pinned commit: a mismatch is an error, because
# fixtures and findings name lines in these exact files.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORPORA="$ROOT/data/corpora"

fetch() {  # name url pin
    local dir="$CORPORA/$1"
    if [ -e "$dir" ]; then
        local head
        head="$(git -C "$dir" rev-parse HEAD 2>/dev/null || echo none)"
        if [ "$head" != "$3" ]; then
            echo "ERROR: $dir is at $head, expected $3." >&2
            echo "Re-fetch: rm -rf $dir && bash scripts/fetch_corpora.sh" >&2
            exit 1
        fi
        echo "$1 at pin ${3:0:12}"
        return
    fi
    git init -q "$dir"
    git -C "$dir" remote add origin "$2"
    git -C "$dir" fetch -q --depth 1 origin "$3"
    git -C "$dir" checkout -q FETCH_HEAD
    echo "$1 fetched at ${3:0:12}"
}

mkdir -p "$CORPORA"
# AWS CardDemo, Apache-2.0
fetch carddemo https://github.com/aws-samples/aws-mainframe-modernization-carddemo.git \
    59cc6c2fd7ebd7ef7925cad552a01a4b8b6e4d5e
# IBM CICS Bank Sample Application, EPL-2.0
fetch cbsa https://github.com/cicsdev/cics-banking-sample-application-cbsa.git \
    6727d03718c5eac893b4eb51f5c84d98a1d1f41c
