#!/usr/bin/env bash
# API smoke test against a RUNNING agent (prd-demo serve). Uses curl + python3 for JSON.
#
# !!! WARNING: this seeds a NEW pack at $PACK (default: a fresh temp folder) and SWITCHES THE
# !!! RUNNING AGENT TO IT. If the agent already has a pack open, the script refuses unless
# !!! ALLOW_SWITCH=1. Safer: run it against a throwaway agent on another port:
#
#   PRD_DEMO_CONFIG_DIR=$(mktemp -d) PRD_DEMO_CACHE_DIR=$(mktemp -d) prd-demo serve --port 8799 --offline &
#   URL=http://127.0.0.1:8799 bash scripts/smoke.sh
#
#   URL=http://127.0.0.1:8787 PACK=/tmp/p ALLOW_SWITCH=1 bash scripts/smoke.sh   # switch on purpose
set -euo pipefail
URL=${URL:-http://127.0.0.1:8787}
PACK=${PACK:-$(mktemp -d)/smoke-pack}
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PDFS="$HERE/fixtures/pdfs"
j() { python3 -c "import sys,json; d=json.load(sys.stdin); print(eval(sys.argv[1], {'d': d}))" "$1"; }

echo "== health";  curl -sf "$URL/api/health" | j 'd["model"]["message"]'
CUR=$(curl -sf "$URL/api/pack" | j 'd["path"] if d["open"] else ""')
if [[ -n "$CUR" && "$CUR" != "$PACK" && "${ALLOW_SWITCH:-0}" != 1 ]]; then
  echo "REFUSING: the agent at $URL has pack $CUR open; this script would switch it to $PACK." >&2
  echo "Run against a throwaway agent on another port (see the header), or set ALLOW_SWITCH=1." >&2
  exit 3
fi
echo "== seed pack at $PACK"
curl -sf -X POST "$URL/api/pack/open" -H 'Content-Type: application/json' \
  -d "{\"path\":\"$PACK\",\"mode\":\"seed\"}" | j 'd["counts"]'

ingest() {
  local jid; jid=$(curl -sf -F "file=@$1;type=application/pdf" "$URL/api/ingest" | j 'd["job_id"]')
  for _ in $(seq 1 600); do
    st=$(curl -sf "$URL/api/jobs/$jid" | j 'd["status"]')
    [[ "$st" != running && "$st" != queued ]] && break; sleep 0.2
  done
  echo "$jid"
}

echo "== empty ingest body -> 400 (not 500)"
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$URL/api/ingest" -H 'Content-Type: application/json' -d '')
[[ "$code" == 400 ]] || { echo "expected 400, got $code" >&2; exit 1; }; echo "$code"

echo "== ingest Paper A"
A=$(ingest "$PDFS/paper-a-paraphrase-contamination.pdf")
curl -sf "$URL/api/jobs/$A" | j '[(k, v["text"][:90]+"…") for k, v in d["card"]["summary"].items()]'
for n in 1 2 3; do
  echo "-- layer $n"; curl -sf "$URL/api/cards/$A/layers/$n" | j '[(s["title"], [i.get("src_id") for i in s.get("items", [])] if "items" in s else s.get("label")) for s in d["slots"]]'
done
echo "-- unfiled cards (kept in the cache until swiped)"
curl -sf "$URL/api/jobs" | j '[i["title"][:50] for i in d["items"]]'
echo "== right swipe (library)"
curl -sf -X POST "$URL/api/cards/$A/decision" -H 'Content-Type: application/json' -d '{"shelf":"library"}' | j 'd["message"]'

echo "== ingest Paper E (unrelated) -> Layer 2 should be empty"
E=$(ingest "$PDFS/paper-e-soil-moisture-tomato.pdf")
curl -sf "$URL/api/cards/$E/layers/2" | j '[s["empty"] for s in d["slots"]]'
echo "== left swipe (casual)"
curl -sf -X POST "$URL/api/cards/$E/decision" -H 'Content-Type: application/json' -d '{"shelf":"casual"}' | j 'd["message"]'

echo "== bad input"
B=$(ingest "$PDFS/negative-scanned-no-text.pdf"); curl -sf "$URL/api/jobs/$B" | j 'd["error"]["message"]'

echo "== shelves"
curl -sf "$URL/api/shelves/library" | j '[i["id"] for i in d["items"]]'
curl -sf "$URL/api/shelves/casual"  | j '[i["id"] for i in d["items"]]'
echo "== daily refresh"
curl -sf "$URL/api/digest/preview" | j 'd["subject"]'
curl -sf -X POST "$URL/api/digest/send" | j 'd["message"]'
echo "== files on disk"
find "$PACK" -type f -not -name .gitkeep | sort | sed "s|$PACK/||"
echo "SMOKE OK (pack: $PACK)"
