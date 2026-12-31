param(
    [switch]$SkipPackage,
    [switch]$RestoreLocalBackup
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$Program,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Falha no comando: $Program $($Arguments -join ' ') (codigo $LASTEXITCODE)."
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "       MANUTENCAO AUTOMATICA DO ZORO" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# 1. Confirma repositorio, branch e estado local.
$root = & git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) {
    throw "Esta pasta nao e um repositorio Git."
}
$branch = (& git branch --show-current).Trim()
if (-not $branch) {
    throw "Nao foi possivel identificar a branch atual."
}
if ($branch -eq "main") {
    throw "Atualizacao automatica da main bloqueada. Entre em uma branch de trabalho."
}
$dirty = & git status --porcelain
if ($LASTEXITCODE -ne 0) {
    throw "Nao foi possivel verificar o estado do Git."
}
if ($dirty) {
    Write-Host $dirty -ForegroundColor Yellow
    throw "Existem alteracoes locais. Nada foi atualizado. Proteja ou revise essas alteracoes primeiro."
}
$upstream = (& git rev-parse --abbrev-ref --symbolic-full-name "@{u}" 2>$null)
if ($LASTEXITCODE -ne 0 -or -not $upstream) {
    throw "A branch atual nao acompanha uma branch remota. Configure o upstream antes."
}

Write-Host "[1/6] Atualizando referencias do GitHub..." -ForegroundColor Cyan
Invoke-Native -Program "git" -Arguments @("fetch", "origin", "--prune")
Write-Host "[2/6] Atualizando a branch atual sem merge..." -ForegroundColor Cyan
Invoke-Native -Program "git" -Arguments @("pull", "--ff-only")

if ($RestoreLocalBackup) {
    Write-Host "Restaurando o backup local solicitado, sem apaga-lo..." -ForegroundColor Cyan
    $stashLines = & git stash list --format="%gd%x09%gs"
    if ($LASTEXITCODE -ne 0) {
        throw "Nao foi possivel consultar os stashes."
    }
    $stashMatch = $stashLines | Where-Object { $_ -like "*backup-local-zoro-antes-atualizar-organizador*" } | Select-Object -First 1
    if (-not $stashMatch) {
        throw "O backup local esperado nao foi encontrado. Nenhum stash foi removido."
    }
    $stashRef = ($stashMatch -split "`t", 2)[0]
    Invoke-Native -Program "git" -Arguments @("stash", "apply", "--index", $stashRef)
    Write-Host "Backup aplicado. O stash original continua guardado." -ForegroundColor Green
}

# 2. Testes com a biblioteca padrao: nao exige pytest.
Write-Host "[3/6] Executando testes automatizados..." -ForegroundColor Cyan
Invoke-Native -Program "python" -Arguments @("-m", "unittest", "discover", "-s", "tests", "-v")

# 3. Compila os arquivos Python sem iniciar o Zoro.
Write-Host "[4/6] Verificando sintaxe dos arquivos Python..." -ForegroundColor Cyan
Invoke-Native -Program "python" -Arguments @(
    "-m", "compileall", "-q",
    "-x", "[\\/](\.git|\.venv|venv|env|backup|backups|node_modules|entregas_revisao)[\\/]",
    "."
)

# 4. Mostra o plano de pastas sem mover nada.
Write-Host "[5/6] Verificando a organizacao das pastas (somente simulacao)..." -ForegroundColor Cyan
Invoke-Native -Program "python" -Arguments @("organizador.py", "organizar-pastas")

# 5. Gera pacote opcional; nao envia nada pela rede.
if (-not $SkipPackage) {
    Write-Host "[6/6] Preparando pacote local de revisao..." -ForegroundColor Cyan
    Invoke-Native -Program "python" -Arguments @("organizador.py", "preparar-pacote-revisao")
}
else {
    Write-Host "[6/6] Pacote ignorado por solicitacao (-SkipPackage)." -ForegroundColor DarkYellow
}

Write-Host ""
Write-Host "MANUTENCAO CONCLUIDA." -ForegroundColor Green
Write-Host "Branch: $branch"
Write-Host "Upstream: $upstream"
Write-Host "O Zoro nao foi iniciado e nenhuma pasta foi movida."
