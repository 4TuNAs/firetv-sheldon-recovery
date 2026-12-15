#!/usr/bin/env bash
# Reconstructed read-only diagnostic commands; output may contain private identifiers.
# Usage: ADB=adb SERIAL=YOUR_SERIAL bash scripts/diagnostics.sh > local-diagnostics.txt
set -u
ADB=${ADB:-adb}
args=(); if [[ -n ${SERIAL:-} ]]; then args=(-s "$SERIAL"); fi
run(){ "$ADB" "${args[@]}" "$@"; }
run shell 'for p in ro.product.model ro.product.device ro.build.display.id ro.build.version.incremental ro.build.fingerprint ro.build.version.release ro.boot.verifiedbootstate ro.boot.flash.locked ro.crypto.state sys.boot_completed; do echo "$p=$(getprop "$p")"; done; uptime; pidof system_server; getenforce; df -h /data /cache; cat /proc/partitions; cat /proc/loadavg'
run shell 'getprop | grep -i rescue; getprop sys.boot.reason'
run shell 'for f in /sys/block/mmcblk0/device/life_time /sys/block/mmcblk0/device/pre_eol_info; do echo "$f"; cat "$f"; done'
run logcat -b crash -d
run shell 'logcat -b system -d | grep -iE "watchdog|rescueparty|system_server.*died|OTAUnavailableException|OtaService" | tail -n 80'