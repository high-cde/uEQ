#!/usr/bin/env bash
set -euo pipefail

TARGET_HOST="${1:-192.168.1.211}"
TARGET_USER="${2:-kali}"
REMOTE_DIR="${3:-~/zdos-staging}"
SRC_DIR="/data/data/com.termux/files/home/zdos-staging"

echo "Verifica sintassi script..."
python3 -m py_compile "$SRC_DIR/worker.py" "$SRC_DIR/verifier.py" "$SRC_DIR/stats.py"

echo "Test connessione SSH verso ${TARGET_USER}@${TARGET_HOST}..."
ssh -o ConnectTimeout=5 -o BatchMode=yes "${TARGET_USER}@${TARGET_HOST}" "mkdir -p ${REMOTE_DIR}"

echo "Trasferimento file sorgente..."
scp "$SRC_DIR/README.md" "$SRC_DIR/worker.py" "$SRC_DIR/verifier.py" "$SRC_DIR/stats.py" "${TARGET_USER}@${TARGET_HOST}:${REMOTE_DIR}/"

echo "Deploy completato su ${TARGET_USER}@${TARGET_HOST}:${REMOTE_DIR}"
