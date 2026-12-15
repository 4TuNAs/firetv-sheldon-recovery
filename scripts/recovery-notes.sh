#!/usr/bin/env bash
# Reconstructed command template for an already-rooted, owned AFTSS/sheldon.
# NOT the recovered original transcript. No automatic reboot or update scheduling.
# Performs only package staging and map generation after explicit --prepare.
set -euo pipefail
ADB=${ADB:-adb}; SERIAL=${SERIAL:?Set SERIAL to the USB ADB device serial}
OTA=${OTA:-sheldon-stock.bin}; SU=/data/local/tmp/gl/su
run(){ "$ADB" -s "$SERIAL" "$@"; }
prop(){ run shell getprop "$1" | tr -d '\r'; }
root(){ run shell "$SU -c '$1'"; }
if [[ ${1:-} != --prepare ]]; then
  echo 'Read README first; use --prepare only if model/build/root match exactly.'; exit 2
fi
[[ $(prop ro.product.device) == sheldon && $(prop ro.product.model) == AFTSS ]]
[[ $(prop ro.build.display.id) == *PS7708.5501N* || $(prop ro.build.fingerprint) == *PS7708.5501N* ]]
[[ $(prop ro.crypto.state) == unencrypted ]]
root id | grep -q 'uid=0'
python3 "$(dirname "$0")/download_stock.py" "$OTA"
run shell df -h /data /cache
# Check that the existing recovery environment is not already scheduled for an update.
root 'test ! -s /cache/recovery/command && test ! -e /cache/recovery/block.map && test -x /system/bin/uncrypt'
read -r -p 'Enough free space, stable power, correct device, and a backup? Type PREPARE: ' answer
[[ $answer == PREPARE ]]
run push "$OTA" /data/local/tmp/sheldon-stock.bin
root 'md5sum /data/local/tmp/sheldon-stock.bin' | grep -qi '^3552309b55c6532ee42b1e527d7b9986 '
root 'mkdir -p /cache/recovery && sync && /system/bin/uncrypt /data/local/tmp/sheldon-stock.bin /cache/recovery/block.map'
root 'cat /cache/recovery/block.map' | tr -d '\r' > block.map.local
python3 "$(dirname "$0")/check_block_map.py" block.map.local
printf '%s\n' 'Map validated. No recovery command written and no reboot performed.' 'See README for the historical recovery mechanism and manual next steps.' 'Do not move, edit or delete the OTA after mapping.'