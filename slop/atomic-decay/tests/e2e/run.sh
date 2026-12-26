#!/bin/sh
# Playwright e2e against a mock PeerJS (no network). Needs: pip install playwright && playwright install chromium
cd "$(dirname "$0")/../.." || exit 1
python3 -m http.server 8766 >/dev/null 2>&1 & S=$!
sleep 1
fail=""
for t in menu solo online3 online2 optimistic relay offline rooms lobby review review3 review4 decay; do
  echo "== $t"; python3 tests/e2e/$t.py > /tmp/ad-e2e-$t.log 2>&1 || fail="$fail $t"; tail -25 /tmp/ad-e2e-$t.log
done
kill $S
[ -z "$fail" ] || { echo "FAILED:$fail"; exit 1; }
echo "all e2e passed"
