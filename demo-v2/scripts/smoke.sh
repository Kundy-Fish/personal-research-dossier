#!/usr/bin/env bash
# End-to-end smoke: start the agent, hit the API, ingest Paper A, file it, check graph + identity.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -x .venv/bin/prd-demo-v2 ]]; then
  echo "error: install first: python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'" >&2
  exit 2
fi
if [[ ! -f web/dist/index.html ]]; then
  echo "error: build the UI first: cd web && npm ci && npm run build" >&2
  exit 2
fi

TMP="$(mktemp -d)"
trap 'kill $PID 2>/dev/null || true; rm -rf "$TMP"' EXIT
export PRD_DEMO_V2_CONFIG_DIR="$TMP/config"
export PRD_DEMO_V2_CACHE_DIR="$TMP/cache"
PACK="$TMP/pack"
PORT="${PORT:-8799}"

.venv/bin/prd-demo-v2 init "$PACK" --seed >/dev/null
.venv/bin/prd-demo-v2 serve --pack "$PACK" --port "$PORT" --offline >/dev/null 2>"$TMP/serve.log" &
PID=$!

ok() { curl -sf "http://127.0.0.1:$PORT$1"; }
for i in $(seq 1 50); do
  if ok /api/health >/dev/null; then break; fi
  sleep 0.1
  if ! kill -0 "$PID" 2>/dev/null; then
    echo "server died:" >&2; cat "$TMP/serve.log" >&2; exit 1
  fi
  if [[ $i -eq 50 ]]; then echo "timeout waiting for server" >&2; exit 1; fi
done

echo "health: $(ok /api/health | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["ok"], d["version"], d["push"]["enabled"])')"
html="$(curl -sf "http://127.0.0.1:$PORT/")"
echo "$html" | grep -q 'id="root"' || { echo "UI was not served" >&2; exit 1; }

ident="$(ok /api/identity)"
echo "identity: $(printf '%s' "$ident" | python3 -c 'import sys,json; print(json.load(sys.stdin)["text"])')"
graph="$(ok /api/graph)"
echo "graph: $(printf '%s' "$graph" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["counts"])')"

PDF="$ROOT/fixtures/pdfs/paper-a-paraphrase-contamination.pdf"
job="$(curl -sf -F "file=@$PDF;filename=paper-a.pdf;type=application/pdf" "http://127.0.0.1:$PORT/api/ingest")"
jid="$(printf '%s' "$job" | python3 -c 'import sys,json; print(json.load(sys.stdin)["job_id"])')"
echo "ingested $jid"
st=""
status=""
for i in $(seq 1 80); do
  st="$(ok /api/jobs/$jid)"
  status="$(printf '%s' "$st" | python3 -c 'import sys,json; print(json.load(sys.stdin)["status"])')"
  if [[ "$status" == "ready" || "$status" == "error" || "$status" == "duplicate" ]]; then
    echo "job status: $status"
    break
  fi
  sleep 0.1
done
[[ "$status" == "ready" ]] || { echo "$st" >&2; exit 1; }

printf '%s' "$st" | python3 -c 'import sys,json
j=json.load(sys.stdin); c=j["card"]
assert c["summary"]["methodology"]["text"]
assert c["quotes"]
assert c["provenance_graph"]["nodes"]
assert any(n["kind"]=="point" for n in c["provenance_graph"]["nodes"])
assert c["figures"], "expected extracted figures on Paper A"
print("card: points ok, quotes", len(c["quotes"]), "figures", len(c["figures"]), "prov nodes", len(c["provenance_graph"]["nodes"]))'

page="$(curl -sf "http://127.0.0.1:$PORT/api/cards/$jid/pages/1" -o "$TMP/p.png" -w "%{http_code} %{size_download}")"
echo "page render: $page"
python3 -c "p=open('$TMP/p.png','rb').read(); assert p[:8]==b'\\x89PNG\\r\\n\\x1a\\n', p[:16]"

dec="$(curl -sf -X POST "http://127.0.0.1:$PORT/api/cards/$jid/decision" -H 'Content-Type: application/json' -d '{"shelf":"library"}')"
src="$(printf '%s' "$dec" | python3 -c 'import sys,json; print(json.load(sys.stdin)["src_id"])')"
echo "filed $src"
ident2="$(ok /api/identity)"
printf '%s' "$ident2" | python3 -c 'import sys,json; d=json.load(sys.stdin); print("identity after file:", d["text"]); assert d["library"]==5, d'

g2="$(ok /api/graph)"
printf '%s' "$g2" | python3 -c "import sys,json; d=json.load(sys.stdin); assert any(n['id']=='$src' for n in d['nodes']), d['counts']"
echo "SMOKE OK"
