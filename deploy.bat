@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"

set DJANGO_SETTINGS_MODULE=web_smknj.production_settings
rem Secrets come from deploy.env (gitignored). Format: KEY=value per line.
for /f "usebackq tokens=1,* delims==" %%A in ("%~dp0deploy.env") do set "%%A=%%B"
rem Hosts, DB, CSRF origins, HTTPS and TLS-proxy flags are read from deploy.env.
rem Settings fall back to production defaults when they are not set there.
env\Scripts\python.exe manage.py collectstatic --noinput
if errorlevel 1 exit /b 1

env\Scripts\waitress-serve.exe --host=0.0.0.0 --port=8000 web_smknj.wsgi:application
