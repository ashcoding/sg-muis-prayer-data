#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

echo "=== Verifying committed JSON files (SHA-256 / SHA-1 / MD5) ==="
sha256sum -c CHECKSUMS.sha256
sha1sum -c CHECKSUMS.sha1
md5sum -c CHECKSUMS.md5

if [[ -d "${REPO_ROOT}/MUIS_PDF" ]] && [[ -n "$(ls -A "${REPO_ROOT}/MUIS_PDF" 2>/dev/null)" ]]; then
  echo ""
  echo "=== Verifying local official MUIS PDFs (SHA-256 / SHA-1 / MD5) ==="
  sha256sum -c CHECKSUMS_MUIS_PDF.sha256
  sha1sum -c CHECKSUMS_MUIS_PDF.sha1
  md5sum -c CHECKSUMS_MUIS_PDF.md5
else
  echo ""
  echo "Note: MUIS_PDF/ not present locally. Run ./scripts/download_muis_pdfs.sh to download and verify official MUIS PDFs."
fi

echo ""
echo "All checksum verifications passed!"
