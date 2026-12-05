#!/bin/sh
# Runs emmc_expand.py with whichever Python the printer has (the same search as oc-plugin).
HERE=$(cd "$(dirname "$0")/.." && pwd)
export PATH=$PATH:/sbin:/usr/sbin:/opt/bin:/opt/sbin
for py in /usr/data/python-hf/bin/python3 /usr/data/opencreator/klipper/klippy-env/bin/python python3; do
    if command -v "$py" >/dev/null 2>&1; then
        exec "$py" "$HERE/emmc_expand.py" "$@"
    fi
done
if [ -x /usr/prog/Python-3.8.2/bin/python3 ]; then
    LD_LIBRARY_PATH=/usr/prog/Python-3.8.2/lib:/usr/prog/openssl-1.0.2d/lib:/usr/prog/libffi-3.4.4/lib \
        exec /usr/prog/Python-3.8.2/bin/python3 "$HERE/emmc_expand.py" "$@"
fi
echo "emmc-expand: no Python found" >&2
exit 1
