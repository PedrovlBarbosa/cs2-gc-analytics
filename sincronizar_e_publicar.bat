@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "SUMMARY_FILE=%TEMP%\cs2_sync_summary_%RANDOM%.txt"
set "NEW_MATCHES=0"
set "RUN_ID="

echo ==============================================
echo   CS2 Discordial - Sincronizar e Publicar
echo ==============================================
echo.

echo [1/5] Atualizando repositorio local com origin/main...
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
echo [2/5] Coletando novas partidas ^(GC + Leetify^)...
python sync_now.py --no-push --write-summary "%SUMMARY_FILE%"
if errorlevel 1 (
    if exist "%SUMMARY_FILE%" del /q "%SUMMARY_FILE%" >nul 2>&1
    echo [ERRO] Falha ao executar sync_now.py. Verifique config.json e sua conexao.
    pause
    exit /b 1
)
if exist "%SUMMARY_FILE%" (
    for /f "usebackq tokens=1,2 delims==" %%A in ("%SUMMARY_FILE%") do (
        if "%%A"=="NEW_MATCHES" set "NEW_MATCHES=%%B"
    )
    del /q "%SUMMARY_FILE%" >nul 2>&1
)
echo [INFO] Novas partidas unicas detectadas localmente: %NEW_MATCHES%

echo.
echo [3/5] Garantindo envio de gc_stats.db para o GitHub...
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
echo [4/5] Disparando build, deploy e notificacao Discord...
gh workflow run sync_stats.yml -f new_matches=%NEW_MATCHES% -f trigger_source=local_bat
if errorlevel 1 (
    echo [AVISO] Workflow remoto ainda sem inputs; disparando modo compativel...
    gh workflow run sync_stats.yml
    if errorlevel 1 (
        echo [ERRO] Falha ao disparar o workflow no GitHub Actions. Verifique se o 'gh' esta autenticado.
        pause
        exit /b 1
    )
)

echo.
echo [5/5] Acompanhando execucao no GitHub Actions...
timeout /t 4 /nobreak >nul
for /f "usebackq delims=" %%I in (`gh run list --workflow=sync_stats.yml --event=workflow_dispatch --limit 1 --json databaseId --jq ".[0].databaseId"`) do set "RUN_ID=%%I"
if defined RUN_ID (
    echo Acompanhando run #%RUN_ID%...
    gh run watch %RUN_ID% --exit-status
    if errorlevel 1 (
        echo [ERRO] O workflow #%RUN_ID% terminou com falha. Verifique os logs com: gh run view %RUN_ID% --log
        pause
        exit /b 1
    )
    echo.
    echo Concluido com sucesso! Site atualizado e Discord notificado.
) else (
    echo [AVISO] Nao foi possivel identificar o ID do run. Acompanhe manualmente com: gh run list
)
echo Site: https://cs2-discordial.pages.dev
pause
