#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python_cmd=${PYTHON:-python3}
if ! command -v "$python_cmd" >/dev/null 2>&1 || ! "$python_cmd" -c 'import sys; raise SystemExit(0 if sys.version_info.major == 3 else 1)' >/dev/null 2>&1; then
  python_cmd=python
fi
if ! command -v "$python_cmd" >/dev/null 2>&1 || ! "$python_cmd" -c 'import sys; raise SystemExit(0 if sys.version_info.major == 3 else 1)' >/dev/null 2>&1; then
  echo "Python 3 is required." >&2
  exit 1
fi

exec "$python_cmd" -I "$script_dir/workspace.py" init "$@"
