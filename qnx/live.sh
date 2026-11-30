#!/bin/sh
uname -a
echo SEAGUARDIAN_QNX_READY
read verb token
if [ "$verb" != INIT ]; then exit 2; fi
case "$token" in
    ''|*[!a-zA-Z0-9_-]*) exit 2 ;;
esac
export SEAGUARDIAN_TOKEN="$token"
exec seaguardian /tmp/seaguardian-live.jsonl
