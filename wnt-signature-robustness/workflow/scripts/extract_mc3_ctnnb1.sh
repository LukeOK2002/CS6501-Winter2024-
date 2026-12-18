#!/usr/bin/env bash
# Stream the MC3 MAF once and keep (1) every CTNNB1 row, with the header, and
# (2) the list of all tumour sample barcodes present (= exome sequenced and in MC3).
# Columns are found by name, never by position.
# Usage: extract_mc3_ctnnb1.sh MAF.gz OUT_CTNNB1.tsv OUT_SAMPLES.txt
set -euo pipefail
maf=$1; out_ctn=$2; out_smp=$3
mkdir -p "$(dirname "$out_ctn")" "$(dirname "$out_smp")"

gzip -cd "$maf" | awk -F'\t' -v ctn="$out_ctn" -v smp="$out_smp" '
  /^#/ { next }
  !h {
    for (i = 1; i <= NF; i++) { if ($i == "Hugo_Symbol") g = i; if ($i == "Tumor_Sample_Barcode") b = i }
    if (!g || !b) { print "required columns Hugo_Symbol / Tumor_Sample_Barcode not found" > "/dev/stderr"; exit 2 }
    print > ctn; h = 1; next
  }
  { n++; print $b | ("sort -u > " smp) }
  $g == "CTNNB1" { k++; print > ctn }
  END { printf "MAF data rows: %d; CTNNB1 rows: %d\n", n, k > "/dev/stderr" }
'
echo "unique tumour sample barcodes: $(wc -l < "$out_smp")"
