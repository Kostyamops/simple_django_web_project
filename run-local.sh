#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
base="$HOME/.local/share/web-lab2"
venv="$HOME/.venvs/auto-practice"
mkdir -p "$base"
if [ ! -x "$venv/bin/python" ]; then
    uv venv --python 3.10 "$venv"
fi
uv pip install --python "$venv/bin/python" -r requirements.txt
if [ ! -f "$base/auto-secret" ]; then
    "$venv/bin/python" -c 'import secrets; print(secrets.token_urlsafe(50))' > "$base/auto-secret"
fi
export DJANGO_SECRET_KEY="$(cat "$base/auto-secret")"
if [ ! -f "$base/pgdata/PG_VERSION" ]; then
    initdb -D "$base/pgdata" -A peer --auth-host=reject --locale=C -E UTF8
fi
if ! pg_ctl -D "$base/pgdata" status >/dev/null; then
    pg_ctl -D "$base/pgdata" -l "$base/postgres.log" -o "-k '$base' -p 55432 -c listen_addresses=''" start
fi
export POSTGRES_HOST="$base" POSTGRES_PORT=55432 POSTGRES_DB=auto_practice AUTO_DEMO=1
unset POSTGRES_USER POSTGRES_PASSWORD
if ! psql -h "$base" -p 55432 -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='auto_practice'" | grep -qx 1; then
    createdb -h "$base" -p 55432 -T template0 --locale-provider=icu --icu-locale=ru-RU auto_practice
fi
"$venv/bin/python" manage.py migrate --noinput
"$venv/bin/python" manage.py seed_demo
exec "$venv/bin/python" manage.py runserver 127.0.0.1:8001 --noreload
