# Script de test pour vérifier l'authentification JWT sur /mobile/receptions/

$BASE_URL = "http://localhost:8000"
$TOKEN_URL = "$BASE_URL/mobile/api/token/"
$RECEPTIONS_URL = "$BASE_URL/mobile/receptions/"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  TEST DE L'AUTHENTIFICATION JWT - /mobile/receptions/" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Vérifier si le serveur est en cours d'exécution
Write-Host ""
Write-Host "Vérification du serveur Django..." -ForegroundColor Yellow
try {
    $testResponse = Invoke-WebRequest -Uri "$BASE_URL/admin/" -Method GET -TimeoutSec 2 -ErrorAction Stop
    Write-Host "✅ Serveur Django détecté sur $BASE_URL" -ForegroundColor Green
} catch {
    Write-Host "❌ ERREUR: Le serveur Django ne semble pas être en cours d'exécution sur $BASE_URL" -ForegroundColor Red
    Write-Host ""
    Write-Host "Veuillez démarrer le serveur Django avec:" -ForegroundColor Yellow
    Write-Host "  python manage.py runserver" -ForegroundColor White
    Write-Host ""
    Write-Host "Puis relancez ce script de test." -ForegroundColor Yellow
    exit 1
}

# Test 1: Sans token
Write-Host ""
Write-Host "============================================================" -ForegroundColor Yellow
Write-Host "  TEST 1: Appel sans token JWT" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Yellow
Write-Host "Requête: GET $RECEPTIONS_URL"

try {
    $response = Invoke-WebRequest -Uri $RECEPTIONS_URL -Method GET -ErrorAction Stop
    $statusCode = $response.StatusCode
    $body = $response.Content
} catch {
    if ($_.Exception.Response) {
        $statusCode = $_.Exception.Response.StatusCode.value__
        try {
            $stream = $_.Exception.Response.GetResponseStream()
            $reader = New-Object System.IO.StreamReader($stream)
            $body = $reader.ReadToEnd()
        } catch {
            $body = $_.Exception.Message
        }
    } else {
        $statusCode = 0
        $body = $_.Exception.Message
    }
}

Write-Host "Status Code: $statusCode" -ForegroundColor $(if ($statusCode -eq 401) { "Green" } else { "Red" })
Write-Host "Response: $($body.Substring(0, [Math]::Min(200, $body.Length)))"

if ($statusCode -eq 401) {
    Write-Host "✅ SUCCÈS: L'endpoint rejette correctement les requêtes sans token" -ForegroundColor Green
    $TEST1_PASSED = $true
} else {
    Write-Host "❌ ÉCHEC: Attendu 401, reçu $statusCode" -ForegroundColor Red
    $TEST1_PASSED = $false
}

# Test 2: Obtenir un token
Write-Host ""
Write-Host "============================================================" -ForegroundColor Yellow
Write-Host "  TEST 2: Obtenir un token JWT" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Yellow
Write-Host "Requête: POST $TOKEN_URL"
Write-Host "Body: {`"username`": `"userpda`", `"password`": `"Adminadmin2025`"}"

$body = @{
    username = "userpda"
    password = "Adminadmin2025"
} | ConvertTo-Json

$headers = @{
    "Content-Type" = "application/json"
}

try {
    $response = Invoke-WebRequest -Uri $TOKEN_URL -Method POST -Body $body -Headers $headers -ErrorAction Stop
    $statusCode = $response.StatusCode
    $responseData = $response.Content | ConvertFrom-Json
    $accessToken = $responseData.access
    $refreshToken = $responseData.refresh
    
    Write-Host "Status Code: $statusCode" -ForegroundColor Green
    Write-Host "✅ SUCCÈS: Token obtenu" -ForegroundColor Green
    Write-Host "   Access Token: $($accessToken.Substring(0, [Math]::Min(50, $accessToken.Length)))..."
    $TEST2_PASSED = $true
    $HAS_TOKEN = $true
} catch {
    if ($_.Exception.Response) {
        $statusCode = $_.Exception.Response.StatusCode.value__
        try {
            $stream = $_.Exception.Response.GetResponseStream()
            $reader = New-Object System.IO.StreamReader($stream)
            $errorBody = $reader.ReadToEnd()
        } catch {
            $errorBody = $_.Exception.Message
        }
    } else {
        $statusCode = 0
        $errorBody = $_.Exception.Message
    }
    Write-Host "Status Code: $statusCode" -ForegroundColor Red
    Write-Host "❌ ÉCHEC: Impossible d'obtenir le token" -ForegroundColor Red
    Write-Host "   Response: $errorBody"
    $TEST2_PASSED = $false
    $HAS_TOKEN = $false
    $accessToken = $null
}

# Test 3: Avec token valide
if ($HAS_TOKEN -and $accessToken) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Yellow
    Write-Host "  TEST 3: Appel avec token JWT valide" -ForegroundColor Yellow
    Write-Host "============================================================" -ForegroundColor Yellow
    Write-Host "Requête: GET $RECEPTIONS_URL"
    Write-Host "Header: Authorization: Bearer $($accessToken.Substring(0, [Math]::Min(50, $accessToken.Length)))..."
    
    $headers = @{
        "Authorization" = "Bearer $accessToken"
        "Content-Type" = "application/json"
    }
    
    try {
        $response = Invoke-WebRequest -Uri $RECEPTIONS_URL -Method GET -Headers $headers -ErrorAction Stop
        $statusCode = $response.StatusCode
        $responseData = $response.Content
        
        Write-Host "Status Code: $statusCode" -ForegroundColor Green
        
        if ($statusCode -eq 200) {
            $data = $responseData | ConvertFrom-Json
            $count = if ($data -is [Array]) { $data.Count } else { "N/A" }
            Write-Host "✅ SUCCÈS: L'endpoint accepte le token JWT" -ForegroundColor Green
            Write-Host "   Nombre de réceptions: $count"
            if ($data -is [Array] -and $data.Count -gt 0) {
                Write-Host "   Exemple de réception: $($data[0] | ConvertTo-Json -Depth 2 -Compress)"
            }
            $TEST3_PASSED = $true
        } elseif ($statusCode -eq 204) {
            Write-Host "✅ SUCCÈS: L'endpoint accepte le token JWT (aucune réception disponible)" -ForegroundColor Green
            $TEST3_PASSED = $true
        } else {
            Write-Host "❌ ÉCHEC: Status code inattendu: $statusCode" -ForegroundColor Red
            $TEST3_PASSED = $false
        }
    } catch {
        if ($_.Exception.Response) {
            $statusCode = $_.Exception.Response.StatusCode.value__
            try {
                $stream = $_.Exception.Response.GetResponseStream()
                $reader = New-Object System.IO.StreamReader($stream)
                $errorBody = $reader.ReadToEnd()
            } catch {
                $errorBody = $_.Exception.Message
            }
        } else {
            $statusCode = 0
            $errorBody = $_.Exception.Message
        }
        Write-Host "Status Code: $statusCode" -ForegroundColor Red
        
        if ($statusCode -eq 401) {
            Write-Host "❌ ÉCHEC: Token rejeté (401 Unauthorized)" -ForegroundColor Red
        } elseif ($statusCode -eq 403) {
            Write-Host "❌ ÉCHEC: Accès interdit (403 Forbidden)" -ForegroundColor Red
        } else {
            Write-Host "❌ ÉCHEC: Status code inattendu: $statusCode" -ForegroundColor Red
        }
        Write-Host "   Response: $($errorBody.Substring(0, [Math]::Min(500, $errorBody.Length)))"
        $TEST3_PASSED = $false
    }
} else {
    Write-Host ""
    Write-Host "⚠️  TEST 3 ignoré: Pas de token disponible" -ForegroundColor Yellow
    $TEST3_PASSED = $false
}

# Test 4: Avec token invalide
Write-Host ""
Write-Host "============================================================" -ForegroundColor Yellow
Write-Host "  TEST 4: Appel avec token JWT invalide" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Yellow
Write-Host "Requête: GET $RECEPTIONS_URL"
Write-Host "Header: Authorization: Bearer invalid_token_12345"

$headers = @{
    "Authorization" = "Bearer invalid_token_12345"
    "Content-Type" = "application/json"
}

try {
    $response = Invoke-WebRequest -Uri $RECEPTIONS_URL -Method GET -Headers $headers -ErrorAction Stop
    $statusCode = $response.StatusCode
    Write-Host "Status Code: $statusCode" -ForegroundColor Red
    Write-Host "❌ ÉCHEC: Attendu 401, reçu $statusCode" -ForegroundColor Red
    $TEST4_PASSED = $false
} catch {
    if ($_.Exception.Response) {
        $statusCode = $_.Exception.Response.StatusCode.value__
        try {
            $stream = $_.Exception.Response.GetResponseStream()
            $reader = New-Object System.IO.StreamReader($stream)
            $errorBody = $reader.ReadToEnd()
        } catch {
            $errorBody = $_.Exception.Message
        }
    } else {
        $statusCode = 0
        $errorBody = $_.Exception.Message
    }
    Write-Host "Status Code: $statusCode" -ForegroundColor $(if ($statusCode -eq 401) { "Green" } else { "Red" })
    
    if ($statusCode -eq 401) {
        Write-Host "✅ SUCCÈS: L'endpoint rejette correctement les tokens invalides" -ForegroundColor Green
        $TEST4_PASSED = $true
    } else {
        Write-Host "❌ ÉCHEC: Attendu 401, reçu $statusCode" -ForegroundColor Red
        Write-Host "   Response: $($errorBody.Substring(0, [Math]::Min(200, $errorBody.Length)))"
        $TEST4_PASSED = $false
    }
}

# Résumé
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  RÉSUMÉ DES TESTS" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$test1Status = if ($TEST1_PASSED) { "✅ PASSÉ" } else { "❌ ÉCHOUÉ" }
$test1Color = if ($TEST1_PASSED) { "Green" } else { "Red" }
Write-Host "  Test 1 (Sans token):           " -NoNewline
Write-Host $test1Status -ForegroundColor $test1Color

$test2Status = if ($TEST2_PASSED) { "✅ PASSÉ" } else { "❌ ÉCHOUÉ" }
$test2Color = if ($TEST2_PASSED) { "Green" } else { "Red" }
Write-Host "  Test 2 (Obtenir token):        " -NoNewline
Write-Host $test2Status -ForegroundColor $test2Color

$test3Status = if ($TEST3_PASSED) { "✅ PASSÉ" } else { "❌ ÉCHOUÉ" }
$test3Color = if ($TEST3_PASSED) { "Green" } else { "Red" }
Write-Host "  Test 3 (Avec token valide):    " -NoNewline
Write-Host $test3Status -ForegroundColor $test3Color

$test4Status = if ($TEST4_PASSED) { "✅ PASSÉ" } else { "❌ ÉCHOUÉ" }
$test4Color = if ($TEST4_PASSED) { "Green" } else { "Red" }
Write-Host "  Test 4 (Avec token invalide):  " -NoNewline
Write-Host $test4Status -ForegroundColor $test4Color

Write-Host "============================================================" -ForegroundColor Cyan

if ($TEST1_PASSED -and $TEST2_PASSED -and $TEST3_PASSED -and $TEST4_PASSED) {
    Write-Host "  ✅ TOUS LES TESTS SONT PASSÉS" -ForegroundColor Green
    exit 0
} else {
    Write-Host "  ❌ CERTAINS TESTS ONT ÉCHOUÉ" -ForegroundColor Red
    exit 1
}

