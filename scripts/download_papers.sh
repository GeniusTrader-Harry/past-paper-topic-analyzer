#!/usr/bin/env bash
# Past-paper sweep template.
#
# Usage: edit BASE, PATTERN, and the loop ranges to match the exam board.
# Probes the first URL before sweeping; validates each download is a real PDF;
# logs to _download_log.txt. Re-runs are idempotent.
#
# Defaults below are for CAIE 9708 (AS/A Level Economics) Paper 2.
# Adapt PATTERN and the loops for other boards/papers.

set -u

BASE="https://pastpapers.papacambridge.com/directories/CAIE/CAIE-pastpapers/upload"
SUBJECT_CODE="9708"
PAPER_NUM="2"          # which paper (1, 2, 3, 4 for CAIE)
OUTROOT="Papers"

YEARS=(21 22 23 24 25)
SESSIONS=(s w m)       # s=May/June, w=Oct/Nov, m=Feb/March
VARIANTS=(1 2 3)

mkdir -p "${OUTROOT}"
LOG="${OUTROOT}/_download_log.txt"
echo "year session variant http_code size_bytes" > "${LOG}"

# ---- Probe phase: confirm URL pattern works on ONE file ----
PROBE_FNAME="${SUBJECT_CODE}_s${YEARS[0]}_qp_${PAPER_NUM}${VARIANTS[1]}.pdf"
PROBE_URL="${BASE}/${PROBE_FNAME}"
echo "Probing: ${PROBE_URL}"
PROBE_TMP=$(mktemp)
if ! curl -sL -o "${PROBE_TMP}" -w "%{http_code}" "${PROBE_URL}" | grep -q 200; then
  echo "PROBE FAILED. Check BASE / PATTERN / mirror availability before sweeping."
  rm -f "${PROBE_TMP}"
  exit 1
fi
if [ "$(head -c 4 "${PROBE_TMP}" | xxd -p)" != "25504446" ]; then
  echo "Probe returned non-PDF content. Check the URL pattern or try a different mirror."
  rm -f "${PROBE_TMP}"
  exit 1
fi
rm -f "${PROBE_TMP}"
echo "Probe OK — sweeping..."
echo ""

# ---- Sweep phase ----
for yy in "${YEARS[@]}"; do
  year="20${yy}"
  mkdir -p "${OUTROOT}/${year}"
  for ses in "${SESSIONS[@]}"; do
    for var in "${VARIANTS[@]}"; do
      fname="${SUBJECT_CODE}_${ses}${yy}_qp_${PAPER_NUM}${var}.pdf"
      out="${OUTROOT}/${year}/${fname}"
      if [ -f "${out}" ] && [ -s "${out}" ]; then
        size=$(stat -f%z "${out}" 2>/dev/null || stat -c%s "${out}")
        echo "${year} ${ses} ${var} SKIP ${size}" >> "${LOG}"
        continue
      fi
      code=$(curl -sL -o "${out}" -w "%{http_code}" "${BASE}/${fname}")
      if [ "${code}" = "200" ]; then
        magic=$(head -c 4 "${out}" | xxd -p)
        if [ "${magic}" = "25504446" ]; then
          size=$(stat -f%z "${out}" 2>/dev/null || stat -c%s "${out}")
          echo "${year} ${ses} ${var} 200 ${size}" >> "${LOG}"
        else
          rm -f "${out}"
          echo "${year} ${ses} ${var} NOT_PDF 0" >> "${LOG}"
        fi
      else
        rm -f "${out}"
        echo "${year} ${ses} ${var} ${code} 0" >> "${LOG}"
      fi
    done
  done
done

echo "Done. Summary:"
column -t "${LOG}" | tail -n +1
echo ""
ok=$(grep -c " 200 " "${LOG}" || true)
sk=$(grep -c " SKIP " "${LOG}" || true)
echo "Downloaded ${ok} new + ${sk} skipped (already present)."
