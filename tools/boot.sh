#!/bin/sh
# stop the project's private emulator (it locks the image), rebuild, boot the new build
cd "$(dirname "$0")" || exit 1
D=../work/emulator/duckstation
py -3.11 $D/duck.py status | grep -q '"running": true' && { py -3.11 $D/duck.py stop >/dev/null; sleep 1; }
PYTHONIOENCODING=utf-8 py -3.11 build.py > ../work/source/build.log 2>&1 || { tail -5 ../work/source/build.log; exit 1; }
tail -2 ../work/source/build.log
py -3.11 $D/duck.py start "$(cygpath -m "$(ls -t ../work/output/*.cue | head -1)")" --debug >/dev/null
