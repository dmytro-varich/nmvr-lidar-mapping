#!/usr/bin/env bash
set -e

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if docker compose version >/dev/null 2>&1; then
    compose=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
    compose=(docker-compose)
else
    printf 'Docker Compose is required. Install the Docker Compose plugin or docker-compose.\n' >&2
    exit 1
fi
compose+=( -f compose.yaml )

case "${1:-up}" in
    up)
        mkdir -p results
        action=(up -d --build)
        ;;
    down) exec "${compose[@]}" down ;;
    config) action=(config) ;;
    *) printf 'Usage: %s [up|down|config]\n' "$0" >&2; exit 2 ;;
esac

if grep -qi microsoft /proc/sys/kernel/osrelease; then
    if [[ ! -d /mnt/wslg/.X11-unix || ! -d /usr/lib/wsl ]]; then
        printf 'WSLg is required. Update WSL and run from its desktop-enabled distribution.\n' >&2
        exit 1
    fi
    compose+=(-f compose.wsl.yaml)
    graphics_device=/dev/dxg
else
    # A local DISPLAY can contain a screen suffix, for example :0.0.
    display_number=${DISPLAY##*:}
    if [[ -z ${DISPLAY:-} || ! -S /tmp/.X11-unix/X${display_number%%.*} ]]; then
        printf 'Run this command from a Linux desktop session with X11 or XWayland.\n' >&2
        exit 1
    fi
    export NMVR_X11_HOSTNAME="$(hostname)"
    export NMVR_XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
    if [[ ! -f $NMVR_XAUTHORITY || ! -r $NMVR_XAUTHORITY ]]; then
        printf 'Cannot read X11 authorization file: %s\n' "$NMVR_XAUTHORITY" >&2
        exit 1
    fi
    compose+=(-f compose.linux.yaml)
    graphics_device=/dev/dri
fi

if [[ -e $graphics_device && ${NMVR_SOFTWARE_RENDERING:-0} != 1 ]]; then
    exec "${compose[@]}" -f - "${action[@]}" <<YAML
services:
  ros2_jazzy:
    devices:
      - "$graphics_device:$graphics_device"
YAML
fi

exec "${compose[@]}" -f - "${action[@]}" <<'YAML'
services:
  ros2_jazzy:
    environment:
      LIBGL_ALWAYS_SOFTWARE: "1"
YAML
