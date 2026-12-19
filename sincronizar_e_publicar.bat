@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ==============================================
echo   CS2 Discordial - Sincronizar e Publicar
echo ==============================================
echo.

echo [1/4] Atualizando repositorio local com origin/main...
git fetch origin
if errorlevel 1 (
    echo [ERRO] Falha ao executar git fetch origin. Verifique sua internet/autenticacao Git.
    pause
    exit /b 1
)
git pull --ff-only origin main
if errorlevel 1 (
    echo [AVISO] Fast-forward nao foi possivel; tentando merge seguro ^(priorizando banco local^)...
    git merge -X ours --no-edit origin/main
    if errorlevel 1 (
        echo [ERRO] Falha ao sincronizar com origin/main.
        pause
        exit /b 1
    )
)

echo.
echo [2/4] Coletando novas partidas ^(GC + Leetify^)...
python sync_now.py
if errorlevel 1 (
    echo [ERRO] Falha ao executar sync_now.py. Verifique config.json e sua conexao.
    pause
    exit /b 1
)

echo.
echo [3/4] Garantindo envio de gc_stats.db para o GitHub...
git add gc_stats.db
git diff --cached --quiet -- gc_stats.db
if errorlevel 1 (
    git commit -m "chore: local sync gc_stats.db"
    if errorlevel 1 (
        echo [ERRO] Falha ao commitar gc_stats.db.
        pause
        exit /b 1
    )
)
git push origin main
if errorlevel 1 (
    echo [ERRO] Falha ao enviar atualizacoes para o GitHub.
    pause
    exit /b 1
)

echo.
echo [4/4] Disparando build e deploy na Cloudflare Pages...
gh workflow run sync_stats.yml
if errorlevel 1 (
    echo [ERRO] Falha ao disparar o workflow no GitHub Actions. Verifique se o 'gh' esta autenticado.
    pause
    exit /b 1
)

echo.
echo Concluido! O site https://cs2-discordial.pages.dev sera atualizado em ~1 minuto.
pause
