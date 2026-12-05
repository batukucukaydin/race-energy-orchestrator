#!/bin/zsh
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

WEB_DIR="$ROOT_DIR/src/race_energy_orchestrator/web"
mkdir -p docs docs/assets
cp -X "$WEB_DIR"/*.html docs/
cp -X "$WEB_DIR"/assets/*.css "$WEB_DIR"/assets/*.js docs/assets/
PLOTLY_JS="$(python3 -c 'from pathlib import Path; import plotly; print(Path(plotly.__file__).parent / "package_data" / "plotly.min.js")')"
cp "$PLOTLY_JS" docs/assets/plotly.min.js
