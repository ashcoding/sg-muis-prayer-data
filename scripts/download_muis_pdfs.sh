#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PDF_DIR="${REPO_ROOT}/MUIS_PDF"
mkdir -p "${PDF_DIR}"

download() {
  local url="$1"
  local dest="$2"
  echo "Downloading ${dest}..."
  curl -fsSL \
    -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" \
    -H "Referer: https://www.muis.gov.sg/" \
    "${url}" -o "${PDF_DIR}/${dest}"
}

# Official MUIS Prayer Timetables (https://www.muis.gov.sg/resources/islamic-calendar/)
download "https://isomer-user-content.by.gov.sg/48/01b5692f-0f2c-44cb-b2bb-dbae0d4c4583/Prayer%20Timetable%202027.pdf" "Prayer Timetable 2027.pdf"
download "https://isomer-user-content.by.gov.sg/48/f989baef-c5eb-440e-b3bb-874626a0664e/Prayer%20timetable%202026.pdf" "Prayer Timetable 2026.pdf"
download "https://isomer-user-content.by.gov.sg/48/fd9dda10-fd78-42bb-8226-a6524f850d7a/Prayer%20Timetable%202025.pdf" "Prayer Timetable 2025.pdf"
download "https://isomer-user-content.by.gov.sg/48/5961f069-b088-42f2-878f-b226c84aa181/Prayer%20Timetable%202024.pdf" "Prayer Timetable 2024.pdf"

# Official MUIS Key Islamic Dates (https://www.muis.gov.sg/resources/islamic-calendar/)
download "https://isomer-user-content.by.gov.sg/48/4a8d0536-8441-4a35-8903-4ce20905cf51/Takwim%202027_Final.pdf" "Key Islamic Dates 2027.pdf"
download "https://isomer-user-content.by.gov.sg/48/6f89c0a6-757b-4c4e-ab89-d451aa6405db/Key%20Islamic%20dates%202026.pdf" "Key Islamic Dates 2026.pdf"
download "https://isomer-user-content.by.gov.sg/48/dfde2135-387e-4448-97b5-7a7a77068f46/Key%20Islamic%20Dates%202025.pdf" "Key Islamic Dates 2025.pdf"
download "https://isomer-user-content.by.gov.sg/48/18c40c0c-3f6d-4717-a0e3-6ea13c057533/Key%20Islamic%20Dates%202024.pdf" "Key Islamic Dates 2024.pdf"

echo "All 8 official MUIS PDFs downloaded to ${PDF_DIR}."

if [[ -f "${REPO_ROOT}/CHECKSUMS_MUIS_PDF.sha256" ]]; then
  echo "Verifying downloaded PDFs against CHECKSUMS_MUIS_PDF.sha256..."
  (cd "${REPO_ROOT}" && sha256sum -c CHECKSUMS_MUIS_PDF.sha256)
fi
