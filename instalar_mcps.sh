#!/usr/bin/env bash
# Instala los servidores MCP de terceros que usa Jony en ./mcps (no se incluyen en el repositorio).
# Requisitos: git, uv (https://docs.astral.sh/uv/), Node.js (npx) para eurostat, oecd y fred.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p mcps
# Versión de Python fija: algunos MCP dependen de paquetes que aún no compilan con la más reciente
PY="${JONY_PYTHON:-3.12}"
clonar() {  # clonar <url> <carpeta>
  if [ -d "mcps/$2/.git" ]; then git -C "mcps/$2" pull --ff-only; else git clone --depth 1 "$1" "mcps/$2"; fi
}
clonar https://github.com/es-ine/mcp ine-mcp
clonar https://github.com/AlbertoUAH/datos-gob-es-mcp.git datos-gob-es-mcp
clonar https://github.com/c-cf/imf-data-mcp.git imf-data-mcp
clonar https://github.com/anshumax/world_bank_mcp_server.git world_bank_mcp_server
(cd mcps/ine-mcp && uv sync --python "$PY")
(cd mcps/imf-data-mcp && uv sync --python "$PY")
(cd mcps/world_bank_mcp_server && uv sync --python "$PY")
# datos.gob.es: entorno propio sin sentence-transformers (búsqueda semántica desactivada)
(cd mcps/datos-gob-es-mcp && uv venv --allow-existing --python "$PY" .venv && grep -v sentence-transformers requirements.txt > requisitos_jony.txt \
  && uv pip install --python .venv/bin/python -r requisitos_jony.txt)
echo "MCP instalados. Comprueba con: uv run python -m estadista.probar_mcp"
