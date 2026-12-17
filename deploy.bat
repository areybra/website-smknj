
@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"

if not exist "%~dp0deploy.env" (
    echo [deploy] deploy.env tidak ditemukan. Salin deploy.env.example menjadi deploy.env lalu isi nilainya.
    exit /b 1
)
if not exist "env\Scripts\python.exe" (
    echo [deploy] Virtualenv env tidak ditemukan. Buat virtualenv lalu jalankan pip install -r requirements.txt.
    exit /b 1
)

set "DJANGO_SETTINGS_MODULE=web_smknj.production_settings"
rem Secrets come from deploy.env (gitignored). Format: KEY=value per line.
for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%~dp0deploy.env") do if not "%%B"=="" set "%%A=%%B"

if "%DJANGO_BIND_HOST%"=="" set "DJANGO_BIND_HOST=0.0.0.0"
if "%DJANGO_BIND_PORT%"=="" set "DJANGO_BIND_PORT=8000"

env\Scripts\python.exe manage.py migrate --noinput
if errorlevel 1 exit /b 1

env\Scripts\python.exe manage.py collectstatic --noinput
if errorlevel 1 exit /b 1

env\Scripts\waitress-serve.exe --host=%DJANGO_BIND_HOST% --port=%DJANGO_BIND_PORT% web_smknj.wsgi:application
