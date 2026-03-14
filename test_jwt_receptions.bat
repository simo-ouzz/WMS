@echo off
REM Script de test pour vérifier l'authentification JWT sur /mobile/receptions/
REM Nécessite curl.exe

set BASE_URL=http://localhost:8000
set TOKEN_URL=%BASE_URL%/mobile/api/token/
set RECEPTIONS_URL=%BASE_URL%/mobile/receptions/

echo ============================================================
echo   TEST DE L'AUTHENTIFICATION JWT - /mobile/receptions/
echo ============================================================

REM Test 1: Sans token
echo.
echo ============================================================
echo   TEST 1: Appel sans token JWT
echo ============================================================
echo Requête: GET %RECEPTIONS_URL%
curl -s -w "\nHTTP_CODE:%{http_code}" "%RECEPTIONS_URL%" > temp_response.txt
for /f "tokens=*" %%a in (temp_response.txt) do set RESPONSE=%%a
for /f "tokens=2 delims=:" %%a in ("%RESPONSE%") do set HTTP_CODE=%%a
echo Status Code: %HTTP_CODE%

if "%HTTP_CODE%"=="401" (
    echo ✅ SUCCÈS: L'endpoint rejette correctement les requêtes sans token
    set TEST1_PASSED=true
) else (
    echo ❌ ÉCHEC: Attendu 401, reçu %HTTP_CODE%
    set TEST1_PASSED=false
)

REM Test 2: Obtenir un token
echo.
echo ============================================================
echo   TEST 2: Obtenir un token JWT
echo ============================================================
echo Requête: POST %TOKEN_URL%
echo Body: {"username": "userpda", "password": "Adminadmin2025"}
curl -s -w "\nHTTP_CODE:%{http_code}" -X POST "%TOKEN_URL%" ^
    -H "Content-Type: application/json" ^
    -d "{\"username\": \"userpda\", \"password\": \"Adminadmin2025\"}" > temp_token.txt
for /f "tokens=*" %%a in (temp_token.txt) do set TOKEN_RESPONSE=%%a
for /f "tokens=2 delims=:" %%a in ("%TOKEN_RESPONSE%") do set HTTP_CODE=%%a

if "%HTTP_CODE%"=="200" (
    echo ✅ SUCCÈS: Token obtenu
    REM Extraire le token (simplifié)
    echo   Vérifiez le fichier temp_token.txt pour le token complet
    set TEST2_PASSED=true
    set HAS_TOKEN=true
) else (
    echo ❌ ÉCHEC: Impossible d'obtenir le token
    set TEST2_PASSED=false
    set HAS_TOKEN=false
)

REM Note: Les tests 3 et 4 nécessitent l'extraction du token depuis la réponse JSON
REM Ceci est simplifié pour Windows batch - utilisez PowerShell ou le script Python pour un test complet

echo.
echo ============================================================
echo   RÉSUMÉ DES TESTS
echo ============================================================
echo   Test 1 (Sans token):           %TEST1_PASSED%
echo   Test 2 (Obtenir token):        %TEST2_PASSED%
echo.
echo   Note: Pour des tests complets, utilisez le script Python
echo   ou testez manuellement avec Postman/curl
echo ============================================================

del temp_response.txt 2>nul
del temp_token.txt 2>nul

pause

