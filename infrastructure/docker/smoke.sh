#!/usr/bin/env bash
# End-to-end check of the Compose stack. Run after `docker compose up -d --build`.
# Everything goes through the web container (nginx -> api -> PostgreSQL), as a browser would.
set -euo pipefail
BASE=${BASE:-http://localhost:8080/api}
j() { python3 -c "import sys,json; d=json.load(sys.stdin); print(d$1)"; }

echo "waiting for the stack"
for i in $(seq 1 90); do curl -fsS "$BASE/ready" >/dev/null 2>&1 && break; sleep 5; done
curl -fsS "$BASE/ready" | tee /dev/stderr | grep -q '"status":"ready"'
curl -fsS http://localhost:8080/ | grep -qi "<div id=\"root\"" && echo "front end served"

echo "corpus loaded into PostgreSQL"
curl -fsS "$BASE/legal/corpus" > corpus.json
python3 - <<'PY'
import json
c = json.load(open("corpus.json"))
print({k: c[k] for k in ("acts", "provisions", "constitutional_articles", "judgments")})
assert c["acts"] >= 22 and c["provisions"] >= 1882 and c["constitutional_articles"] == 13 and c["judgments"] >= 20
PY

echo "full workflow: two users, case, evidence, proceeding, report"
reg() { curl -fsS -X POST "$BASE/auth/register" -H 'Content-Type: application/json' -d "{\"email\":\"$1@example.com\",\"display_name\":\"$1\",\"password\":\"correct horse 42\"}" | j "['token']"; }
SUF=$RANDOM; A=$(reg "smoke-a-$SUF"); B=$(reg "smoke-b-$SUF")
ha=(-H "Authorization: Bearer $A" -H 'Content-Type: application/json'); hb=(-H "Authorization: Bearer $B" -H 'Content-Type: application/json')
CASE=$(curl -fsS -X POST "$BASE/cases" "${ha[@]}" -d '{"title":"Unpaid invoice","summary":"A freelance developer built a website under a written contract; the final invoice of Rs 30,000 is unpaid.","state":"Tamil Nadu","dispute_date":"2026-03-15","amount_claimed":"30000.00"}' | j "['id']")
TOKEN=$(curl -fsS -X POST "$BASE/cases/$CASE/invitations" "${ha[@]}" -d "{\"email\":\"smoke-b-$SUF@example.com\",\"role\":\"party_b\"}" | j "['token']")
curl -fsS -X POST "$BASE/invitations/accept" "${hb[@]}" -d "{\"token\":\"$TOKEN\"}" >/dev/null
for h in A B; do t=$([ $h = A ] && echo "$A" || echo "$B"); curl -fsS -X POST "$BASE/cases/$CASE/consent" -H "Authorization: Bearer $t" -H 'Content-Type: application/json' -d '{"process_case":true}' >/dev/null; done
curl -fsS -X POST "$BASE/cases/$CASE/submissions" "${ha[@]}" -d '{"statement":"I delivered the website under the contract and the final invoice is unpaid."}' >/dev/null
curl -fsS -X POST "$BASE/cases/$CASE/submissions" "${hb[@]}" -d '{"statement":"The coupon feature in the contract was never delivered."}' >/dev/null
printf 'INVOICE 17 dated 15 March 2026. Final milestone Rs. 30,000 payable on delivery of the website.\n' > invoice.txt
EV=$(curl -fsS -X POST "$BASE/cases/$CASE/evidence" -H "Authorization: Bearer $A" -F title="Final invoice" -F kind=invoice -F file=@invoice.txt)
echo "$EV" | j "['scan_status']"   # clean when ClamAV ran in the container, not_scanned otherwise
PROC=$(curl -fsS -X POST "$BASE/cases/$CASE/proceedings" "${ha[@]}" -d '{"skip_human":true,"mode":"standard"}' | j "['id']")
for i in $(seq 1 60); do S=$(curl -fsS "$BASE/proceedings/$PROC" "${ha[@]}" | j "['status']"); [ "$S" = completed ] && break; sleep 2; done
[ "$S" = completed ] || { echo "proceeding ended as $S"; curl -s "$BASE/proceedings/$PROC" "${ha[@]}" | head -c 600; exit 1; }
curl -fsS "$BASE/proceedings/$PROC/report/verify" "${ha[@]}" | grep -q '"intact":true' && echo "report intact"
curl -fsS "$BASE/proceedings/$PROC/report?format=pdf" -H "Authorization: Bearer $A" | head -c 4 | grep -q '%PDF' && echo "PDF export works (font present)"
curl -fsS "$BASE/cases/$CASE/evidence/$(echo "$EV" | j "['id']")/file" -H "Authorization: Bearer $B" | grep -q "INVOICE 17" && echo "evidence stored and served"
[ "$(curl -s -o /dev/null -w '%{http_code}' "$BASE/cases/$CASE")" = 401 ] && echo "unauthenticated access refused"
echo "$CASE $PROC $A" > smoke.state
echo "SMOKE OK"
