#!/bin/sh
set -eu
umask 077
project="${PROJECT_NAME:-all-private-auto}"
port="${HTTP_PORT:-18082}"
bind="${HTTP_BIND:-127.0.0.1}"
url="${PUBLIC_BASE_URL:-http://localhost:$port}"
case "$project" in ''|*[!a-z0-9_-]*) echo 'Invalid PROJECT_NAME' >&2; exit 2;; esac
case "$project" in [a-z0-9]*) ;; *) exit 2;; esac
case "$port" in ''|*[!0-9]*) exit 2;; esac
[ "$port" -gt 0 ] && [ "$port" -le 65535 ] || exit 2
case "$bind" in ''|*[!0-9.:]*) echo 'Invalid HTTP_BIND' >&2;exit 2;; esac
case "$url" in http://*|https://*) ;; *) echo 'Invalid PUBLIC_BASE_URL' >&2;exit 2;; esac
case "$url" in *[!a-zA-Z0-9:/._-]*) echo 'Unsupported character in PUBLIC_BASE_URL' >&2;exit 2;; esac
url="${url%/}"
[ -S /var/run/docker.sock ] || { echo 'Mount /var/run/docker.sock to manage this Docker engine.' >&2; exit 2; }
[ -d /state ] || { echo 'Mount a dedicated persistent volume at /state.' >&2;exit 2; }
# Serialize installation using a short-lived lock directory. A stale lock is an
# explicit error, never an automatic takeover that could collide with an upgrade.
mkdir /state/.install-lock 2>/dev/null || { echo 'Installation already running or stale lock exists.' >&2;exit 2; }
trap 'rmdir /state/.install-lock 2>/dev/null || true' EXIT INT TERM
cp /opt/all-private/compose.yaml /state/compose.yaml
if [ ! -f /state/.env ]; then
  if docker volume inspect "${project}_pg_data" >/dev/null 2>&1 || docker ps -aq --filter "label=com.docker.compose.project=$project" | grep -q .; then
    echo 'Existing project data found without installer configuration. Stop and use its original credentials; choose a different PROJECT_NAME for a fresh installation.' >&2
    exit 2
  fi
  hex(){ od -An -N "$1" -tx1 /dev/urandom | tr -d ' \n'; }
  {
    printf 'COMPOSE_PROJECT_NAME=%s\nPUBLIC_BASE_URL=%s\nHTTP_BIND=%s\nHTTP_PORT=%s\n' "$project" "$url" "$bind" "$port"
    printf 'DB_PASSWORD=%s\nMINIO_ACCESS_KEY=private%s\nMINIO_SECRET_KEY=%s\nLOG_LEVEL=info\n' "$(hex 24)" "$(hex 6)" "$(hex 24)"
  } > /state/.env
  chmod 600 /state/.env
  echo 'Created isolated configuration with fresh random credentials.'
else
  stored_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' /state/.env)
  [ "$stored_project" = "$project" ] || { echo 'Configuration volume belongs to a different project.' >&2;exit 2; }
  echo 'Existing credentials and deployment settings retained.'
fi
# Do not let caller environment override the persistent, installation-owned settings.
while IFS='=' read -r key value; do
  case "$key" in COMPOSE_PROJECT_NAME|PUBLIC_BASE_URL|HTTP_BIND|HTTP_PORT|DB_PASSWORD|MINIO_ACCESS_KEY|MINIO_SECRET_KEY|LOG_LEVEL) export "$key=$value";; *) echo 'Unexpected configuration key' >&2;exit 2;; esac
done < /state/.env
compose(){ docker compose -p "$COMPOSE_PROJECT_NAME" --env-file /state/.env -f /state/compose.yaml "$@"; }
echo 'Pulling seven public images. No GitHub login is required.'
compose pull
compose up -d --pull never --wait --wait-timeout 300
compose ps
echo "All-private is running: $PUBLIC_BASE_URL"
echo 'Open this URL in the browser on the appropriate machine to initialize your enterprise.'
echo 'Keep the installer configuration volume: it contains the passwords needed for future restarts.'
