#!/usr/bin/env bash
# Download one file, verify size and checksum, and write a one-line manifest.
# Usage: download_url.sh URL OUT ALGO EXPECTED BYTES MANIFEST LABEL VERSION
#   ALGO      md5 | sha256
#   EXPECTED  expected checksum, or "-" to record the observed checksum (no published value)
#   BYTES     expected size in bytes, or "-" if unknown
set -euo pipefail
url=$1; out=$2; algo=$3; expected=$4; bytes=$5; manifest=$6; label=$7; version=$8

mkdir -p "$(dirname "$out")"
tmp="$out.part"
echo "[$(date -u +%FT%TZ)] GET $url"
curl --fail --location --silent --show-error --retry 5 --retry-delay 10 --retry-all-errors \
     --output "$tmp" "$url"

obs_bytes=$(stat -c %s "$tmp")
case "$algo" in
  md5)    obs_sum=$(md5sum    "$tmp" | cut -d' ' -f1) ;;
  sha256) obs_sum=$(sha256sum "$tmp" | cut -d' ' -f1) ;;
  *) echo "unknown checksum algorithm: $algo" >&2; exit 2 ;;
esac

status=verified
if [[ "$bytes" != "-" && "$obs_bytes" != "$bytes" ]]; then
  echo "SIZE MISMATCH for $label: expected $bytes, got $obs_bytes" >&2; status=FAILED
fi
if [[ "$expected" == "-" ]]; then
  [[ $status == verified ]] && status=recorded
elif [[ "$obs_sum" != "$expected" ]]; then
  echo "CHECKSUM MISMATCH for $label: expected $expected, got $obs_sum" >&2; status=FAILED
fi

printf 'label\tversion\turl\tfile\tbytes_expected\tbytes_observed\tchecksum_algo\tchecksum_expected\tchecksum_observed\tstatus\tdownloaded_utc\n' > "$manifest"
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$version" "$url" "$out" "$bytes" "$obs_bytes" \
  "$algo" "$expected" "$obs_sum" "$status" "$(date -u +%FT%TZ)" >> "$manifest"
cat "$manifest"

if [[ $status == FAILED ]]; then rm -f "$tmp" "$manifest"; exit 1; fi
mv "$tmp" "$out"
