# 🕌 SG MUIS Prayer Time & Islamic Calendar Data Archive (2024–2027)

[![Verify Data & Checksums](https://github.com/ashcoding/sg-muis-prayer-data/actions/workflows/verify.yml/badge.svg)](https://github.com/ashcoding/sg-muis-prayer-data/actions/workflows/verify.yml)

A public, verifiable JSON archive of **Singapore Muslim Prayer Timetables**, **Daily Islamic Calendars (Gregorian ↔ Hijri)**, and **Key Islamic Dates** sourced from **data.gov.sg** and **MUIS (Majlis Ugama Islam Singapura)**.

This repository serves as:
1. A reliable JSON fallback data source for the [SG Muslim Prayer Timetable from MUIS (Home Assistant Integration)](https://github.com/ashcoding/sg-muslim-prayer-timetable-from-muis).
2. A transparent, hash-verified archive allowing anyone to download all 12 official MUIS PDFs directly from `muis.gov.sg`, verify their SHA-256 / SHA-1 / MD5 hashes, and cross-check every day of the JSON files against the official PDFs.

---

## 📜 Attribution, Licensing & Disclaimer

- **Scripts & Documentation:** Licensed under the [MIT License](LICENSE).
- **Prayer Timetable JSON (`Year/`):** Sourced from [data.gov.sg](https://data.gov.sg/) (published by MUIS) and distributed under the [Singapore Open Data Licence](https://data.gov.sg/open-data-licence).
- **Official MUIS PDFs (`MUIS_PDF/`, local only — not committed to Git):** Downloaded directly from the [MUIS Islamic Calendar page](https://www.muis.gov.sg/resources/islamic-calendar/) strictly for non-commercial community reference and verification. All rights and copyrights to the original PDF documents remain with **Majlis Ugama Islam Singapura (MUIS)**. To keep this repository clean on redistribution rights, `MUIS_PDF/` is in `.gitignore`; use `./scripts/download_muis_pdfs.sh` to fetch the unmodified official PDFs directly from MUIS and verify them against the published hashes below.
- **Key Islamic Dates & Daily Islamic Calendar JSON (`Islamic-Dates/`, `Islamic-Calendar/`):** Extracted directly from the official MUIS Key Islamic Dates and Islamic Calendar PDFs and cross-verified against each other.
- **Disclaimer:** This is an independent community project and is not affiliated with or endorsed by MUIS. Always refer to [muis.gov.sg](https://www.muis.gov.sg/) for official announcements (such as moon-sighting confirmations).

---

## 📂 Repository Structure

```text
├── .github/workflows/verify.yml              # CI: downloads MUIS PDFs, verifies hashes & cross-checks all JSONs
├── README.md
├── LICENSE
├── index.json                                # Machine-readable manifest of years, file paths & data.gov.sg IDs
├── CHECKSUMS.sha256 / .sha1 / .md5           # Hashes for all 12 committed JSON files
├── CHECKSUMS_MUIS_PDF.sha256 / .sha1 / .md5  # Hashes for all 12 official MUIS PDFs (downloaded locally)
├── Year/
│   ├── 2024/SG-MUIS-Prayer-Time-2024.json
│   ├── 2025/SG-MUIS-Prayer-Time-2025.json
│   ├── 2026/SG-MUIS-Prayer-Time-2026.json
│   └── 2027/SG-MUIS-Prayer-Time-2027.json
├── Islamic-Dates/
│   ├── 2024/SG-MUIS-Islamic-Dates-2024.json
│   ├── 2025/SG-MUIS-Islamic-Dates-2025.json
│   ├── 2026/SG-MUIS-Islamic-Dates-2026.json
│   └── 2027/SG-MUIS-Islamic-Dates-2027.json
├── Islamic-Calendar/
│   ├── 2024/SG-MUIS-Islamic-Calendar-2024.json   # Daily Gregorian -> Hijri + Special Dates (366 days)
│   ├── 2025/SG-MUIS-Islamic-Calendar-2025.json   # Daily Gregorian -> Hijri + Special Dates (365 days)
│   ├── 2026/SG-MUIS-Islamic-Calendar-2026.json   # Daily Gregorian -> Hijri + Special Dates (365 days)
│   └── 2027/SG-MUIS-Islamic-Calendar-2027.json   # Daily Gregorian -> Hijri + Special Dates (365 days)
├── MUIS_PDF/                                  # Git-ignored; populated via ./scripts/download_muis_pdfs.sh
└── scripts/
    ├── fetch_datagov_json.py                  # Pulls 2024–2027 prayer JSONs from data.gov.sg
    ├── download_muis_pdfs.sh                  # Downloads all 12 official MUIS PDFs & verifies SHA-256
    ├── verify_json_vs_pdf.py                  # Cross-checks all 4 years (1,461 days x 6 prayers) vs MUIS PDFs
    ├── extract_islamic_dates.py               # Extracts Key Islamic Dates PDFs -> Islamic-Dates/ JSONs
    ├── extract_islamic_calendar.py            # Extracts daily Islamic Calendar PDFs -> Islamic-Calendar/ JSONs
    ├── verify_islamic_calendar.py             # Cross-checks Islamic-Calendar JSONs vs PDFs & Key Islamic Dates
    └── verify_hashes.sh                       # Verifies SHA-256, SHA-1, and MD5 checksums
```

---

## 🔗 Data Sources & Pull Log

> **Source Data Notes (Verbatim Preservation & Upstream PDF Typos):**
> - **2024 Prayer Time Format:** `data.gov.sg`'s raw 2024 dataset uses space-separated 12-hour times (e.g. `"5 44"`), whereas 2025–2027 use colon-separated times (`"05:44"`). Raw upstream values are preserved verbatim; `verify_json_vs_pdf.py` normalizes both when cross-checking.
> - **2024 Key Islamic Dates PDF Typo:** MUIS's official 2024 PDF prints `Islamic New Year (1445H)` next to `1 Muharram 1446` (7 July 2024). Preserved verbatim in `SG-MUIS-Islamic-Dates-2024.json`.
> - **2025 Islamic Calendar PDF Cell Typo:** MUIS's official 2025 Islamic Calendar PDF prints `1445H` inside the `1 Rejab` cell on 1 January 2025 even though the page header says `2025M / 1446H` and `1 Syaaban 1446H` is 31 January 2025; `extract_islamic_calendar.py` uses the correct `1446H` (matching MUIS Key Islamic Dates 2025).
> - **2026 Key Islamic Dates PDF Table 1 Typo:** MUIS's official 2026 Key Islamic Dates PDF prints `1 Muharram 1447H` in Table 1 for 17 June 2026, while Table 2 and the 2026 Islamic Calendar PDF both correctly show `1 Muharram 1448H`.

### Prayer Timetable JSON (`data.gov.sg`)

| Year | File | Dataset ID | Source | Records | Pulled (SGT) |
| :--- | :--- | :--- | :--- | :---: | :--- |
| 2024 | `Year/2024/SG-MUIS-Prayer-Time-2024.json` | `d_dddc19f6c90edd7cff6b57494630ad29` | [Collection 2312](https://data.gov.sg/collections/2312/view) | 366 | `2026-12-27` |
| 2025 | `Year/2025/SG-MUIS-Prayer-Time-2025.json` | `d_e81ea2337599b674c4f645c1af93e0dc` | [Collection 2312](https://data.gov.sg/collections/2312/view) | 365 | `2026-12-27` |
| 2026 | `Year/2026/SG-MUIS-Prayer-Time-2026.json` | `d_d441e7242e78efc566024dd5b0d9829c` | [Collection 2312](https://data.gov.sg/collections/2312/view) | 365 | `2026-12-27` |
| 2027 | `Year/2027/SG-MUIS-Prayer-Time-2027.json` | `d_834d4037a006fcf90d5793012bf67ba9` | [Standalone Dataset](https://data.gov.sg/datasets?query=muis&resultId=d_834d4037a006fcf90d5793012bf67ba9) | 365 | `2026-12-27` |

### Official MUIS PDFs (`muis.gov.sg`)

Source page: https://www.muis.gov.sg/resources/islamic-calendar/

| Local Path (Git-ignored) | Direct Official MUIS PDF URL | Pulled (SGT) |
| :--- | :--- | :--- |
| `MUIS_PDF/Prayer Timetable 2027.pdf` | [Prayer Timetable 2027 PDF](https://isomer-user-content.by.gov.sg/48/01b5692f-0f2c-44cb-b2bb-dbae0d4c4583/Prayer%20Timetable%202027.pdf) | `2026-12-27` |
| `MUIS_PDF/Prayer Timetable 2026.pdf` | [Prayer Timetable 2026 PDF](https://isomer-user-content.by.gov.sg/48/f989baef-c5eb-440e-b3bb-874626a0664e/Prayer%20timetable%202026.pdf) | `2026-12-27` |
| `MUIS_PDF/Prayer Timetable 2025.pdf` | [Prayer Timetable 2025 PDF](https://isomer-user-content.by.gov.sg/48/fd9dda10-fd78-42bb-8226-a6524f850d7a/Prayer%20Timetable%202025.pdf) | `2026-12-27` |
| `MUIS_PDF/Prayer Timetable 2024.pdf` | [Prayer Timetable 2024 PDF](https://isomer-user-content.by.gov.sg/48/5961f069-b088-42f2-878f-b226c84aa181/Prayer%20Timetable%202024.pdf) | `2026-12-27` |
| `MUIS_PDF/Key Islamic Dates 2027.pdf` | [Key Islamic Dates 2027 PDF](https://isomer-user-content.by.gov.sg/48/4a8d0536-8441-4a35-8903-4ce20905cf51/Takwim%202027_Final.pdf) | `2026-12-27` |
| `MUIS_PDF/Key Islamic Dates 2026.pdf` | [Key Islamic Dates 2026 PDF](https://isomer-user-content.by.gov.sg/48/6f89c0a6-757b-4c4e-ab89-d451aa6405db/Key%20Islamic%20dates%202026.pdf) | `2026-12-27` |
| `MUIS_PDF/Key Islamic Dates 2025.pdf` | [Key Islamic Dates 2025 PDF](https://isomer-user-content.by.gov.sg/48/dfde2135-387e-4448-97b5-7a7a77068f46/Key%20Islamic%20Dates%202025.pdf) | `2026-12-27` |
| `MUIS_PDF/Key Islamic Dates 2024.pdf` | [Key Islamic Dates 2024 PDF](https://isomer-user-content.by.gov.sg/48/18c40c0c-3f6d-4717-a0e3-6ea13c057533/Key%20Islamic%20Dates%202024.pdf) | `2026-12-27` |
| `MUIS_PDF/Islamic Calendar 2027.pdf` | [Islamic Calendar 2027 PDF](https://isomer-user-content.by.gov.sg/48/7b56baae-db9c-4cf6-82f4-5deeacf04e49/Islamic%20Calendar%202027M_Final.pdf) | `2027-01-02` |
| `MUIS_PDF/Islamic Calendar 2026.pdf` | [Islamic Calendar 2026 PDF](https://isomer-user-content.by.gov.sg/48/30c9ddc1-63ce-44e2-bb15-7852382c98d9/Islamic%20calendar%202026.pdf) | `2027-01-02` |
| `MUIS_PDF/Islamic Calendar 2025.pdf` | [Islamic Calendar 2025 PDF](https://isomer-user-content.by.gov.sg/48/6ba10401-3c4b-4976-8a88-9e0b141e1fb6/Islamic%20Calendar%202025.pdf) | `2027-01-02` |
| `MUIS_PDF/Islamic Calendar 2024.pdf` | [Islamic Calendar 2024 PDF](https://isomer-user-content.by.gov.sg/48/fedb241e-25d1-4c24-a27c-94b4b7812726/Islamic%20Calendar%202024.pdf) | `2027-01-02` |

---

## 🔐 File Hashes (SHA-256, SHA-1, MD5)

### Committed JSON Files (`CHECKSUMS.sha256` / `.sha1` / `.md5`)

| File | SHA-256 | SHA-1 | MD5 |
| :--- | :--- | :--- | :--- |
| `Islamic-Calendar/2024/SG-MUIS-Islamic-Calendar-2024.json` | `5254b2d924b60110238b32484eed3729c344d02010d653e12f5314fd0668c0d6` | `4ba27d06b570af8958f5888d171ac20776cdcb49` | `f7b5aac37c8e38bf81181f6e3bcde047` |
| `Islamic-Calendar/2025/SG-MUIS-Islamic-Calendar-2025.json` | `7784348c9cfadb5d7d37d6560d0f6f34c319f7561a7503ded85c8922e23a2fd2` | `8b3636bbef20c6ef672dd073f124a36df010f6d3` | `b1800d3349245f7ac473427703524b64` |
| `Islamic-Calendar/2026/SG-MUIS-Islamic-Calendar-2026.json` | `1b825ee4776479265ba14ad9051630bcaf8dc885678dae828977c35b3e1c61ac` | `f62be7aa58025023297c79f060f1ff6476f9922f` | `427d5dea9c2d1c45d4650ca1d4f5f670` |
| `Islamic-Calendar/2027/SG-MUIS-Islamic-Calendar-2027.json` | `e3e8381a5d58e2ec29c6a276df62cacf63d68376e63ea01958c5e09014a24e32` | `78b4185c6f5fa426ded903bcad68f385057bceee` | `6a200105416ed09ca9466732a1bda3d9` |
| `Islamic-Dates/2024/SG-MUIS-Islamic-Dates-2024.json` | `fe97d75e9906602364fe067f0c38192c23ff1c19501eee4bede8982ce37ef3f7` | `1b570b089ed7ce64b9edfed05022ab389668e2ae` | `0c047cd151338a9fc5e1c0343f92e97d` |
| `Islamic-Dates/2025/SG-MUIS-Islamic-Dates-2025.json` | `754ae7a7e7e32778bad88757ec81553cbdd97009553db321fed08d9ba9e002ba` | `1b500ac82d8a69d361e9a5639f893d6399a4f2d7` | `3edb1e0ec33fcfb7f6cbb6620f4bee35` |
| `Islamic-Dates/2026/SG-MUIS-Islamic-Dates-2026.json` | `2777c1aa3de63f1afbccfed00da890cfb324f44e1726640d63931a0b56a8baff` | `f4974fce337983b294ac97756f2f852dffb5a1a5` | `fee48dff79ab3a2d729a41577ae4d29e` |
| `Islamic-Dates/2027/SG-MUIS-Islamic-Dates-2027.json` | `aa509fe6ce72f847dc10a3b86df40351051e908437f6039c3db824ccc7f026fc` | `2746f680a213d4bbc50166bf2cd9febe18937ba5` | `4627747161c9a68f46eda739b87801b3` |
| `Year/2024/SG-MUIS-Prayer-Time-2024.json` | `7438ad4855dcaa67216d1d9c6a7e4c28f69c2c56b8f744b201447e79cdb414ce` | `b808e6710a1082c3e39a0b8986bae0afc90c6c64` | `6133dd95a07fb10c476d212d647fe561` |
| `Year/2025/SG-MUIS-Prayer-Time-2025.json` | `fbb7432e0ba4181b8706c21c7d1dacf3f0f2852986226dc80aa91095e57d9d1e` | `268b3f943aa7a2ac172add74591587bc5dc1ecad` | `f53f70382c11b8c1c5e4a29ee3f49673` |
| `Year/2026/SG-MUIS-Prayer-Time-2026.json` | `b489cfba724402d52f7aab16f8b0de6cd6a1d8e50634ae2df04e16d2e990676d` | `a1e4ea01e00924f37fb1e6709619dc484a5442e8` | `c068d771ada184e90e744909e43cb2ee` |
| `Year/2027/SG-MUIS-Prayer-Time-2027.json` | `cfff3908bbd2909f60f9ccbc408f155e16540905ec202046506c0b95f351fa0d` | `603c960a59d32edee23bccfd5b0d0c1070ec1663` | `6c4ccb4090c53dbfcd7efc3596208068` |

### Official MUIS PDFs (`CHECKSUMS_MUIS_PDF.sha256` / `.sha1` / `.md5`)

| File | SHA-256 | SHA-1 | MD5 |
| :--- | :--- | :--- | :--- |
| `MUIS_PDF/Islamic Calendar 2024.pdf` | `c722f6e92ac151e0cd80740655e80fbbb8abafa1c935e6913985153264ffeb53` | `eabd3eb159bed25b3a0beb5063ef249c31c687f4` | `2249111299000bc6b9ce2946f2fd0070` |
| `MUIS_PDF/Islamic Calendar 2025.pdf` | `5d71ee8ecbf02ac8ddcca53fb2e699e2f4e9d228f6f9bc25d7dcd739500f3fd3` | `6629ef0324e0c48d8c7079c56e064dba5108e081` | `bd097d31d49e29ef06777723ee3f6e5f` |
| `MUIS_PDF/Islamic Calendar 2026.pdf` | `287f24f7ee127502818392416d711e5354613cae1d927fbbb1b55f43aa0aecc5` | `d16c59f9c577a2c744f217fa3b563d546e320b5c` | `86eefc1790049a6b5b28a8cf21eca521` |
| `MUIS_PDF/Islamic Calendar 2027.pdf` | `882c0e9dddac4c31546af33457f18eff5088f432f8784da38db8b8c7f4f275c7` | `518a2c74f0e643d11a8c689ac15ad8e4843337e5` | `6680b57593a2d29411952c2e92fcea77` |
| `MUIS_PDF/Key Islamic Dates 2024.pdf` | `fb986fb7a45fe4247e5b994f6f2b94ee58b83ad4fa823203921acb13f028f182` | `b32961d028ecd32b9e84daa578ba8239018be2b9` | `79d87c162a574d6a506dfe49d697c5d2` |
| `MUIS_PDF/Key Islamic Dates 2025.pdf` | `ab6dbba8c8fa170bb0d9a964f6d7341b89849c5a3ed3bfab571197184c1c8da1` | `1af1bca425e59e0f39959105d214e0f090d66ac6` | `052792a849612c31ee2611130f22940e` |
| `MUIS_PDF/Key Islamic Dates 2026.pdf` | `dda5bb4cc8d274dcd151c50a21a61b716466b7963f5706540af72e9931361031` | `bdd37b365ca83a9a4baec4eb2bece5701a820b8b` | `ff11b6fad9b750d32b27cb7b53e146fc` |
| `MUIS_PDF/Key Islamic Dates 2027.pdf` | `cb4aa4ac07512c88ab60211c157e2589db4fac204de3aabb65d85d3b4e78d5e3` | `92c16fa0a2a728a71b2132269b283e9bca1b7b66` | `f8274107634d55d8de7c4cf2119358c1` |
| `MUIS_PDF/Prayer Timetable 2024.pdf` | `2c1235f13a096c0aae75c0a2259fdd5502a7e0856966f8d3e76904f8e2683343` | `57d8f2efecf4e026fbba9d2aa3361fc26d9d444f` | `c4490425d43dfd2878b93b483e39dbb3` |
| `MUIS_PDF/Prayer Timetable 2025.pdf` | `1ebd5b47e5ba581afa72ac2d63798d272c2df377a1bd205a881b02503df68413` | `a5c854eff78cbea2589a2614aea7e6316a6f39bb` | `a50e92ab877207b0d6e79324d305f265` |
| `MUIS_PDF/Prayer Timetable 2026.pdf` | `7e1936ee2150c05cd99d72b7073e99fcfdb222bc6302d6ff41b03b06ec73a16a` | `36b54e8db50db19413f35b619bd3ccb09e2b8b11` | `2d6f1bffa85754275504e24e28d9ec9a` |
| `MUIS_PDF/Prayer Timetable 2027.pdf` | `761e1be0c103709000dd280e2eaba8aa1a8d30e1e3ef78031bfc6a3fb99914a5` | `c945fb6d15e975200a04355ae006f4b8f96bd403` | `5697b3d7d8ad2c8a7502749ee971df4d` |

---

## ✅ How to Verify Everything Yourself

### 1. Download official MUIS PDFs and verify all hashes (Bash)
```bash
git clone https://github.com/ashcoding/sg-muis-prayer-data.git
cd sg-muis-prayer-data

# Downloads all 12 official PDFs from muis.gov.sg into MUIS_PDF/ (git-ignored) and verifies SHA-256
./scripts/download_muis_pdfs.sh

# Verifies SHA-256, SHA-1, and MD5 for all 12 JSON files and all 12 downloaded MUIS PDFs
./scripts/verify_hashes.sh
```

### 2. Cross-check JSON prayer times & daily Islamic calendar against official MUIS PDFs (Python 3 stdlib only)
```bash
python3 scripts/verify_json_vs_pdf.py
python3 scripts/verify_islamic_calendar.py
```
