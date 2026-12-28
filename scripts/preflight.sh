#!/usr/bin/env bash
# Local inventory only. Do not print hostnames, addresses or device identifiers.
set -euo pipefail
export LC_ALL=C

if (( EUID == 0 )); then
    echo "Run this as the non-root account that will run inference." >&2
    exit 1
fi

printf 'Kernel: %s\n' "$(uname -r)"
lscpu | awk -F ': +' '$1 == "Model name" {print "Processor: " $2; found=1}
    END {if (!found) print "Processor model unavailable"}'
awk '/^MemTotal:/ {printf "Linux-visible memory: %.1f GiB\n", $2/1048576}
     /^MemAvailable:/ {printf "Available memory: %.1f GiB\n", $2/1048576}' /proc/meminfo
df -B1 --output=avail / | awk 'NR==2 {printf "Free on root filesystem: %.1f GiB\n", $1/1073741824}'

if ! command -v vulkaninfo >/dev/null; then
    echo "Vulkan unchecked: vulkaninfo is missing (Ubuntu package: vulkan-tools)." >&2
    exit 2
fi
if ! summary=$(vulkaninfo --summary 2>/dev/null); then
    echo "Vulkan failed. Run vulkaninfo --summary locally to inspect the error." >&2
    exit 3
fi
if ! awk -F '[[:space:]]*=[[:space:]]*' '
    /^[[:space:]]*deviceType[[:space:]]*=/ {
        gpu = ($2 ~ /PHYSICAL_DEVICE_TYPE_(DISCRETE|INTEGRATED)_GPU/)
    }
    /^[[:space:]]*deviceName[[:space:]]*=/ && gpu {
        print "Vulkan GPU: " $2
        found = 1
    }
    END {exit !found}
' <<< "$summary"; then
    echo "No integrated or discrete Vulkan GPU identified. Check the driver and render permissions." >&2
    exit 4
fi
