#!/usr/bin/env bash

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1

if [ -z "$AGNOS_VERSION" ]; then
  export AGNOS_VERSION="20.8-sunnypilot.1"
fi

export STAGING_ROOT="/data/safe_staging"

# Optional HomeConnect backend.
# Default behavior: preserve existing comma.ai environment.
# Sunnylink remains independent.
# Optional persistent device preference.
# File contains only CONNECT_BACKEND=comma or CONNECT_BACKEND=homeconnect.
BACKEND_CONFIG="/persist/homeconnect/backend.conf"

if [ -z "${CONNECT_BACKEND:-}" ] && [ -f "$BACKEND_CONFIG" ]; then
  saved_backend=$(sed -n "s/^CONNECT_BACKEND=//p" "$BACKEND_CONFIG" | head -1)
  case "$saved_backend" in
    comma|homeconnect)
      export CONNECT_BACKEND="$saved_backend"
      ;;
  esac
fi

export CONNECT_BACKEND="${CONNECT_BACKEND:-comma}"

case "$CONNECT_BACKEND" in
  homeconnect)
    # Athena connects to HomeConnect.
    # Keep the existing API backend until compatibility is verified.
    export ATHENA_HOST="wss://connect.networkwilliam.com"
    ;;
  comma)
    # Preserve existing API_HOST and ATHENA_HOST settings.
    ;;
  *)
    echo "Invalid CONNECT_BACKEND: $CONNECT_BACKEND" >&2
    export CONNECT_BACKEND="comma"
    ;;
esac
