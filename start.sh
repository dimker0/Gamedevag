#!/usr/bin/env sh
# Запуск game-agent на Linux и macOS: ./start.sh   или ./start.sh --cli
cd "$(dirname "$0")" || exit 1
exec python3 start.py "$@"
