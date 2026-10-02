#!/usr/bin/env bash
# Recursively deletes LaTeX build artifacts from this directory and all subdirectories.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXTS=(aux log out toc lof lot fls fdb_latexmk synctex.gz bbl blg nav snm vrb xdv)

for ext in "${EXTS[@]}"; do
  find "$DIR" -type f -name "*.${ext}" -print -delete
done
