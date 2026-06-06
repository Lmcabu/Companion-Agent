#!/usr/bin/env bash
# E2E smoke against local FastAPI (docs/API_SPEC.md)
# Prereqs: backend running, optional Supabase + seed_memories.sql applied

set -euo pipefail

BASE="${BASE:-http://127.0.0.1:8000}"
USER_ID="${USER_ID:-00000000-0000-4000-8000-000000000001}"

echo "==> GET /health"
HEALTH=$(curl -sS "$BASE/health")
echo "$HEALTH" | jq .
echo "$HEALTH" | jq -e '.status == "ok"' >/dev/null

echo "==> GET /memory"
curl -sS "$BASE/memory?user_id=$USER_ID" | jq .

echo "==> POST /mood"
curl -sS -X POST "$BASE/mood" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$USER_ID\",
    \"mood_score\": 2,
    \"anxiety_source\": \"work\",
    \"desired_support\": \"comfort\",
    \"note\": \"面试前有点紧张\"
  }" | jq .

echo "==> GET /mood/latest"
curl -sS "$BASE/mood/latest?user_id=$USER_ID" | jq .

echo "==> POST /chat"
CHAT=$(curl -sS -X POST "$BASE/chat" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$USER_ID\",
    \"message\": \"老公我焦虑\"
  }")
echo "$CHAT" | jq .
echo "$CHAT" | jq -e '.reply | length > 0' >/dev/null
echo "$CHAT" | jq -e '.mode == "anxious_mode"' >/dev/null
echo "$CHAT" | jq -e '.reply | contains("老婆")' >/dev/null

echo "==> GET /messages"
curl -sS "$BASE/messages?user_id=$USER_ID" | jq .

echo "==> POST /check-in/generate"
curl -sS -X POST "$BASE/check-in/generate" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"$USER_ID\",
    \"time_of_day\": \"morning\"
  }" | jq .

echo "E2E smoke passed."
