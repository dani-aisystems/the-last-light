#!/usr/bin/env bash
# Bundle three.js scenes (IIFE, file:// safe) and embed the GLB models as base64.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
ESBUILD=/opt/homebrew/lib/node_modules/vercel/node_modules/esbuild/bin/esbuild
cd "$HERE"
"$ESBUILD" scenes.src.js --bundle --format=iife --minify --target=es2019 --outfile="$ROOT/js/scenes.js" --log-level=warning
python3 - "$ROOT" <<'EOF'
import base64, sys, pathlib
root = pathlib.Path(sys.argv[1])
parts = []
for name in ("lighthouse", "island", "radio"):
    b = (root / "assets/models" / f"{name}.glb").read_bytes()
    parts.append(f'"{name}":"{base64.b64encode(b).decode()}"')
(root / "js/models.js").write_text("window.LL_MODELS={" + ",".join(parts) + "};\n")
print("models.js", round((root / "js/models.js").stat().st_size / 1e6, 2), "MB")
EOF
ls -la "$ROOT/js"
