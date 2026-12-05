#!/bin/sh
# Playwright e2e against a mock PeerJS (no network). Needs: pip install playwright && playwright install chromium
cd "$(dirname "$0")/../.." || exit 1
python3 -m http.server 8766 >/dev/null 2>&1 & S=$!
sleep 1
for t in atom solo online3 online2 offline rooms lobby review; do echo "== $t"; python3 tests/e2e/$t.py 2>&1 | tail -25; done
kill $S
