#!/usr/bin/env bash
# Instala Jony con un solo comando:
#   curl -fsSL https://raw.githubusercontent.com/jorgefersw/Jony/main/instalar.sh | bash
# o, dentro de un clon:  ./instalar.sh
# Variables: JONY_REPO (URL del repositorio), JONY_DIR (carpeta de destino, por defecto ./Jony).
set -euo pipefail

JONY_REPO="${JONY_REPO:-https://github.com/jorgefersw/Jony.git}"
JONY_DIR="${JONY_DIR:-Jony}"

falta() { echo "✗ Falta $1. $2" >&2; exit 1; }
command -v git >/dev/null || falta "git" "Instálalo: https://git-scm.com/downloads"
command -v uv >/dev/null || falta "uv" "Instálalo con: curl -LsSf https://astral.sh/uv/install.sh | sh"
command -v npx >/dev/null || falta "Node.js (npx)" "Lo usan los MCP de Eurostat, OCDE y FRED: https://nodejs.org"
command -v claude >/dev/null || echo "ℹ Claude Code no está instalado: https://claude.com/claude-code"

# ¿Ya estamos dentro del repositorio? Si no, se clona (o se actualiza).
aqui="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || pwd)"
if [ -f "$aqui/estadista/procedencia.py" ]; then
  RAIZ="$aqui"
elif [ -d "$JONY_DIR/.git" ]; then
  git -C "$JONY_DIR" pull --ff-only
  RAIZ="$(cd "$JONY_DIR" && pwd)"
else
  git clone --depth 1 "$JONY_REPO" "$JONY_DIR"
  RAIZ="$(cd "$JONY_DIR" && pwd)"
fi
cd "$RAIZ"

echo "→ Entorno de Python (uv sync)"
uv sync --quiet
echo "→ Servidores MCP de terceros"
./instalar_mcps.sh
echo "→ Prueba de la regla de procedencia"
uv run python tests/test_procedencia.py | tail -1

cat <<EOF

✓ Jony instalado en $RAIZ
  cd "$RAIZ" && claude
  y pregunta, por ejemplo: «hazme un gráfico del paro juvenil en España frente a la UE»
EOF
