#!/usr/bin/env bash
# Full audit pass: compile everything, run every tool --check, framework_check,
# the full data check, and the app render check. Writes logs under
# scratch/audit_logs/<run>/ and prints a summary.
set -u
cd /workspace/chats/3aacc65cbfb540f0a222d37a
RUN="${1:-run}"
LOGDIR="scratch/audit_logs/$RUN"
rm -rf "$LOGDIR"; mkdir -p "$LOGDIR"
fail=0

if .venv/bin/python -m compileall -q tools scratch android_scanner_app.py > "$LOGDIR/compile.log" 2>&1; then
  echo "compile=PASS"
else
  echo "compile=FAIL"; cat "$LOGDIR/compile.log"; fail=1
fi

grep -l -- "--check" tools/*.py | sort > "$LOGDIR/check_tools.txt"

run_one() {
  local f="$1" n t code
  n=$(basename "$f" .py)
  t=120
  [ "$n" = "data_check" ] && t=420
  timeout "$t" .venv/bin/python "$f" --check > "$LOGDIR/$n.log" 2>&1
  code=$?
  echo "$code $n"
}
export -f run_one
export LOGDIR

xargs -P 4 -I{} bash -c 'run_one "$@"' _ {} < "$LOGDIR/check_tools.txt" | sort > "$LOGDIR/checks.txt"
TOTAL=$(wc -l < "$LOGDIR/checks.txt")
BAD=$(grep -cv '^0 ' "$LOGDIR/checks.txt" || true)
echo "tool_checks=$TOTAL failed=$BAD"
if [ "$BAD" -ne 0 ]; then
  grep -v '^0 ' "$LOGDIR/checks.txt"
  fail=1
fi

if timeout 180 .venv/bin/python tools/framework_check.py --check > "$LOGDIR/framework.log" 2>&1; then
  echo "framework_check=PASS"
else
  echo "framework_check=FAIL"; fail=1
fi

if timeout 300 .venv/bin/python tools/render_check.py > "$LOGDIR/render.log" 2>&1; then
  echo "render_check=PASS"
else
  echo "render_check=FAIL"; tail -20 "$LOGDIR/render.log"; fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "RESULT=CLEAN"
else
  echo "RESULT=FAIL"
fi
exit "$fail"
