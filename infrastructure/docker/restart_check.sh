#!/usr/bin/env bash
# After `docker compose restart`, the case, the report and the evidence file must still be there.
set -euo pipefail
BASE=${BASE:-http://localhost:8080/api}
read -r CASE PROC A < smoke.state
for i in $(seq 1 90); do curl -fsS "$BASE/ready" >/dev/null 2>&1 && break; sleep 5; done
curl -fsS "$BASE/cases/$CASE" -H "Authorization: Bearer $A" | grep -q '"Unpaid invoice"' && echo "case survived restart (PostgreSQL volume)"
curl -fsS "$BASE/proceedings/$PROC/report/verify" -H "Authorization: Bearer $A" | grep -q '"intact":true' && echo "report survived restart"
EV=$(curl -fsS "$BASE/cases/$CASE/evidence" -H "Authorization: Bearer $A" | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['id'])")
curl -fsS "$BASE/cases/$CASE/evidence/$EV/file" -H "Authorization: Bearer $A" | grep -q "INVOICE 17" && echo "evidence file survived restart (storage volume)"
echo "RESTART OK"
