#!/bin/bash
# Script de test pour vérifier l'authentification JWT sur /mobile/receptions/

BASE_URL="http://localhost:8000"
TOKEN_URL="${BASE_URL}/mobile/api/token/"
RECEPTIONS_URL="${BASE_URL}/mobile/receptions/"

echo "============================================================"
echo "  TEST DE L'AUTHENTIFICATION JWT - /mobile/receptions/"
echo "============================================================"

# Test 1: Sans token
echo ""
echo "============================================================"
echo "  TEST 1: Appel sans token JWT"
echo "============================================================"
echo "Requête: GET ${RECEPTIONS_URL}"
RESPONSE=$(curl -s -w "\n%{http_code}" "${RECEPTIONS_URL}")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')
echo "Status Code: ${HTTP_CODE}"
echo "Response: ${BODY:0:200}"

if [ "$HTTP_CODE" == "401" ]; then
    echo "✅ SUCCÈS: L'endpoint rejette correctement les requêtes sans token"
    TEST1_PASSED=true
else
    echo "❌ ÉCHEC: Attendu 401, reçu ${HTTP_CODE}"
    TEST1_PASSED=false
fi

# Test 2: Obtenir un token
echo ""
echo "============================================================"
echo "  TEST 2: Obtenir un token JWT"
echo "============================================================"
echo "Requête: POST ${TOKEN_URL}"
echo "Body: {\"username\": \"userpda\", \"password\": \"Adminadmin2025\"}"
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "${TOKEN_URL}" \
    -H "Content-Type: application/json" \
    -d '{"username": "userpda", "password": "Adminadmin2025"}')
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')
echo "Status Code: ${HTTP_CODE}"
echo "Response: ${BODY:0:200}"

if [ "$HTTP_CODE" == "200" ]; then
    ACCESS_TOKEN=$(echo "$BODY" | grep -o '"access":"[^"]*' | cut -d'"' -f4)
    if [ -n "$ACCESS_TOKEN" ]; then
        echo "✅ SUCCÈS: Token obtenu"
        echo "   Access Token: ${ACCESS_TOKEN:0:50}..."
        TEST2_PASSED=true
    else
        echo "❌ ÉCHEC: Token non trouvé dans la réponse"
        TEST2_PASSED=false
        ACCESS_TOKEN=""
    fi
else
    echo "❌ ÉCHEC: Impossible d'obtenir le token"
    TEST2_PASSED=false
    ACCESS_TOKEN=""
fi

# Test 3: Avec token valide
if [ -n "$ACCESS_TOKEN" ]; then
    echo ""
    echo "============================================================"
    echo "  TEST 3: Appel avec token JWT valide"
    echo "============================================================"
    echo "Requête: GET ${RECEPTIONS_URL}"
    echo "Header: Authorization: Bearer ${ACCESS_TOKEN:0:50}..."
    RESPONSE=$(curl -s -w "\n%{http_code}" "${RECEPTIONS_URL}" \
        -H "Authorization: Bearer ${ACCESS_TOKEN}" \
        -H "Content-Type: application/json")
    HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
    BODY=$(echo "$RESPONSE" | sed '$d')
    echo "Status Code: ${HTTP_CODE}"
    echo "Response: ${BODY:0:300}"

    if [ "$HTTP_CODE" == "200" ] || [ "$HTTP_CODE" == "204" ]; then
        echo "✅ SUCCÈS: L'endpoint accepte le token JWT"
        TEST3_PASSED=true
    elif [ "$HTTP_CODE" == "401" ]; then
        echo "❌ ÉCHEC: Token rejeté (401 Unauthorized)"
        TEST3_PASSED=false
    elif [ "$HTTP_CODE" == "403" ]; then
        echo "❌ ÉCHEC: Accès interdit (403 Forbidden)"
        TEST3_PASSED=false
    else
        echo "❌ ÉCHEC: Status code inattendu: ${HTTP_CODE}"
        TEST3_PASSED=false
    fi
else
    echo ""
    echo "⚠️  TEST 3 ignoré: Pas de token disponible"
    TEST3_PASSED=false
fi

# Test 4: Avec token invalide
echo ""
echo "============================================================"
echo "  TEST 4: Appel avec token JWT invalide"
echo "============================================================"
echo "Requête: GET ${RECEPTIONS_URL}"
echo "Header: Authorization: Bearer invalid_token_12345"
RESPONSE=$(curl -s -w "\n%{http_code}" "${RECEPTIONS_URL}" \
    -H "Authorization: Bearer invalid_token_12345" \
    -H "Content-Type: application/json")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')
echo "Status Code: ${HTTP_CODE}"
echo "Response: ${BODY:0:200}"

if [ "$HTTP_CODE" == "401" ]; then
    echo "✅ SUCCÈS: L'endpoint rejette correctement les tokens invalides"
    TEST4_PASSED=true
else
    echo "❌ ÉCHEC: Attendu 401, reçu ${HTTP_CODE}"
    TEST4_PASSED=false
fi

# Résumé
echo ""
echo "============================================================"
echo "  RÉSUMÉ DES TESTS"
echo "============================================================"
echo "  Test 1 (Sans token):           $([ "$TEST1_PASSED" = true ] && echo '✅ PASSÉ' || echo '❌ ÉCHOUÉ')"
echo "  Test 2 (Obtenir token):        $([ "$TEST2_PASSED" = true ] && echo '✅ PASSÉ' || echo '❌ ÉCHOUÉ')"
echo "  Test 3 (Avec token valide):    $([ "$TEST3_PASSED" = true ] && echo '✅ PASSÉ' || echo '❌ ÉCHOUÉ')"
echo "  Test 4 (Avec token invalide):  $([ "$TEST4_PASSED" = true ] && echo '✅ PASSÉ' || echo '❌ ÉCHOUÉ')"
echo "============================================================"

if [ "$TEST1_PASSED" = true ] && [ "$TEST2_PASSED" = true ] && [ "$TEST3_PASSED" = true ] && [ "$TEST4_PASSED" = true ]; then
    echo "  ✅ TOUS LES TESTS SONT PASSÉS"
    exit 0
else
    echo "  ❌ CERTAINS TESTS ONT ÉCHOUÉ"
    exit 1
fi

