#!/usr/bin/env bash
# Log memory, load and temperatures every 30 s while benchmarks run, so a restart can be explained afterwards.
#   scripts/resource_watch.sh var/resources.log &        (stop it with kill; it changes nothing on the machine)
out=${1:-var/resources.log}
while true; do
  mem=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  temps=$(for z in /sys/class/thermal/thermal_zone*/temp; do [ -r "$z" ] && printf '%s=%d ' "$(cat "${z%temp}type" 2>/dev/null)" "$(( $(cat "$z") / 1000 ))"; done)
  echo "$(date -u +%FT%TZ) available_mb=$mem load=$(cut -d' ' -f1 /proc/loadavg) $temps" >> "$out"
  sync "$out" 2>/dev/null      # so the last line survives a sudden power-off
  sleep 30
done
