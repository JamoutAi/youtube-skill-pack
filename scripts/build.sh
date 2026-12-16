#!/bin/bash
# Copies the shared rulebook into every skill, then makes the upload zips.
set -e
cd "$(dirname "$0")/.."
rm -rf upload-to-claude && mkdir upload-to-claude
for s in skills/*/; do
  n=$(basename "$s")
  cp scripts/shared-principles.md "$s/references/principles.md"
  (cd skills && zip -qr "../upload-to-claude/$n.zip" "$n" -x "*/__pycache__/*" "*.DS_Store")
done
ls upload-to-claude
