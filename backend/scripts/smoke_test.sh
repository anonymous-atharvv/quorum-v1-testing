#!/bin/bash
set -euo pipefail

BASE_URL="${API_URL:-http://localhost:8000}"
PASS=0
FAIL=0

green() { echo -e "\033[32m$1\033[0m"; }
red() { echo -e "\033[31m$1\033[0m"; }

check() {
    local desc="$1"
    local url="$2"
    local expected="$3"
    shift 3
    local extra_args=("$@")

    if response=$(curl -s -o /dev/null -w "%{http_code}" "${extra_args[@]}" "$url" 2>/dev/null); then
        if [ "$response" = "$expected" ]; then
            green "PASS: $desc (HTTP $response)"
            PASS=$((PASS + 1))
        else
            red "FAIL: $desc (expected $expected, got $response)"
            FAIL=$((FAIL + 1))
        fi
    else
        red "FAIL: $desc (connection error)"
        FAIL=$((FAIL + 1))
    fi
}

echo "Smoke Testing Quorum API at $BASE_URL"
echo "======================================"

check "Health check" "$BASE_URL/health" "200"
check "API root" "$BASE_URL/" "200"

# Auth flow
LOGIN_RESP=$(curl -s -X POST "$BASE_URL/api/v1/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"email":"smoke@test.com","password":"test123"}')
TOKEN=$(echo "$LOGIN_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null || echo "")

if [ -n "$TOKEN" ]; then
    green "PASS: Login successful (got token)"
    PASS=$((PASS + 1))
    AUTH_HEADER="Authorization: Bearer $TOKEN"

    check "Get /api/v1/auth/me" "$BASE_URL/api/v1/auth/me" "200" -H "$AUTH_HEADER"
    check "Get /api/v1/org" "$BASE_URL/api/v1/org" "200" -H "$AUTH_HEADER"
    check "List meetings" "$BASE_URL/api/v1/meetings" "200" -H "$AUTH_HEADER"
    check "List decisions" "$BASE_URL/api/v1/decisions" "200" -H "$AUTH_HEADER"
    check "Intelligence profile" "$BASE_URL/api/v1/intelligence/profile" "200" -H "$AUTH_HEADER"
else
    red "FAIL: Login (no token returned)"
    FAIL=$((FAIL + 1))
fi

echo "======================================"
echo "Results: $PASS passed, $FAIL failed"

if [ "$FAIL" -gt 0 ]; then
    exit 1
fi
