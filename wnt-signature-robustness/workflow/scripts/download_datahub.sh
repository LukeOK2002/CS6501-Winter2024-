#!/usr/bin/env bash
# Download one cBioPortal datahub file at a pinned commit.
# The file is stored in Git LFS: first read the small pointer file at that commit and check
# that its sha256 matches the value in config.yaml (catches a wrong path or config typo),
# then download the real file and verify it against the same sha256.
# Usage: download_datahub.sh COMMIT PATH SHA256 BYTES OUT MANIFEST LABEL
set -euo pipefail
commit=$1; path=$2; sha=$3; bytes=$4; out=$5; manifest=$6; label=$7
here=$(dirname "$0")

pointer=$(curl --fail --location --silent --show-error --retry 5 --retry-all-errors \
  "https://raw.githubusercontent.com/cBioPortal/datahub/$commit/public/$path")
ptr_sha=$(awk '/^oid sha256:/{sub("sha256:","",$2); print $2}' <<<"$pointer")
ptr_size=$(awk '/^size /{print $2}' <<<"$pointer")
if [[ "$ptr_sha" != "$sha" || "$ptr_size" != "$bytes" ]]; then
  echo "LFS pointer for $path at $commit ($ptr_sha, $ptr_size) does not match config ($sha, $bytes)" >&2
  exit 1
fi
echo "LFS pointer matches config: sha256 $sha, $bytes bytes"

bash "$here/download_url.sh" \
  "https://media.githubusercontent.com/media/cBioPortal/datahub/$commit/public/$path" \
  "$out" sha256 "$sha" "$bytes" "$manifest" "$label" "datahub@$commit"
