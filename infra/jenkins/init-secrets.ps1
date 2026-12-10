# Crée les secrets d'amorçage de la chaîne CI/CD locale (dossier secrets\, ignoré par Git).
# Usage (PowerShell, depuis infra\jenkins) :  .\init-secrets.ps1
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force -Path secrets | Out-Null

function Get-Alea([int]$n = 32) {
  $car = [char[]]'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
  $octets = [byte[]]::new($n)
  # Create().GetBytes : compatible Windows PowerShell 5.1 (Fill n'existe que depuis .NET Core).
  $alea = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $alea.GetBytes($octets); $alea.Dispose()
  -join ($octets | ForEach-Object { $car[$_ % $car.Length] })
}
# Un fichier vide compte comme absent : on peut valider à vide puis relancer le script plus tard.
function Test-Rempli($chemin) { (Test-Path $chemin) -and ((Get-Item $chemin).Length -gt 0) }
function Write-SansBom($chemin, $valeur) {
  [System.IO.File]::WriteAllText((Join-Path $PWD $chemin), $valeur, [System.Text.UTF8Encoding]::new($false))
}

if (-not (Test-Rempli 'secrets\jenkins_admin_password')) { Write-SansBom 'secrets\jenkins_admin_password' (Get-Alea 24) }
if (-not (Test-Rempli 'secrets\sonar_db_password'))      { Write-SansBom 'secrets\sonar_db_password' (Get-Alea 32) }
foreach ($f in 'vault_role_id', 'vault_secret_id') {
  if (-not (Test-Rempli "secrets\$f")) {
    $s = Read-Host -AsSecureString "Valeur de $f (docs/EXPLOITATION.md, étape 3.5 ; vide si pas encore connu)"
    $clair = [System.Net.NetworkCredential]::new('', $s).Password
    Write-SansBom "secrets\$f" $clair
  }
}
# Accès restreint à l'utilisateur courant
icacls secrets /inheritance:r /grant:r "$($env:USERNAME):(OI)(CI)F" | Out-Null
Write-Host "Secrets prêts. Mot de passe admin Jenkins : secrets\jenkins_admin_password"
