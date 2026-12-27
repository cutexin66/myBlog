#!/usr/bin/env bash
# Pull main from GitHub, build a candidate image, test it on a copy of the
# database, then atomically switch the production container with rollback.
set -Eeuo pipefail
umask 022

REPO_URL="${MYBLOG_REPO_URL:-https://github.com/cutexin66/myBlog.git}"
BRANCH="${MYBLOG_BRANCH:-main}"
BASE_DIR="${MYBLOG_BASE_DIR:-/opt/myblog}"
REPO_DIR="$BASE_DIR/repo"
DATA_DIR="$BASE_DIR/data"
ENV_FILE="$BASE_DIR/myblog.env"
BACKUP_DIR="$BASE_DIR/backups"
STATE_FILE="$BASE_DIR/deployed-sha"
FAILED_FILE="$BASE_DIR/failed-sha"
IMAGE="myblog:candidate"
CONTAINER="blog"
ROLLBACK_CONTAINER="blog-rollback"
CANDIDATE_CONTAINER="myblog-candidate"
CANDIDATE_PORT="${MYBLOG_CANDIDATE_PORT:-5001}"
LOCK_FILE="/var/lock/myblog-deploy.lock"
MIN_FREE_MB="${MYBLOG_MIN_FREE_MB:-2048}"
FORCE=0
WORK_DIR=""
CANDIDATE_STARTED=0
OLD_STOPPED=0
NEW_STARTED=0
TARGET_SHA=""

if [ "${1:-}" = "--force" ]; then
    FORCE=1
fi

log() {
    printf '[%s] %s\n' "$(date '+%F %T %Z')" "$*"
}

fail() {
    log "ERROR: $*"
    return 1
}

cleanup() {
    local rc=$?
    set +e
    if [ "$CANDIDATE_STARTED" -eq 1 ]; then
        docker rm -f "$CANDIDATE_CONTAINER" >/dev/null 2>&1
    fi
    if [ -n "$WORK_DIR" ] && [ -d "$WORK_DIR" ]; then
        rm -rf "$WORK_DIR"
    fi
    if [ "$rc" -ne 0 ]; then
        if [ "$NEW_STARTED" -eq 1 ]; then
            docker rm -f "$CONTAINER" >/dev/null 2>&1
        fi
        if [ "$OLD_STOPPED" -eq 1 ]; then
            if docker inspect "$ROLLBACK_CONTAINER" >/dev/null 2>&1; then
                docker rename "$ROLLBACK_CONTAINER" "$CONTAINER" >/dev/null 2>&1
            fi
            if docker inspect "$CONTAINER" >/dev/null 2>&1; then
                docker start "$CONTAINER" >/dev/null 2>&1
            fi
        fi
        if [ -n "$TARGET_SHA" ]; then
            printf '%s\n' "$TARGET_SHA" > "$FAILED_FILE" 2>/dev/null
        fi
        log "deployment failed; previous container restored if it was stopped"
    fi
    exit "$rc"
}
trap cleanup EXIT

container_healthy() {
    local name="$1"
    [ "$(docker inspect -f '{{.State.Running}}' "$name" 2>/dev/null || true)" = "true" ] &&
        curl -fsS --max-time 5 -o /dev/null http://127.0.0.1:5000/blog/
}

wait_for_http() {
    local url="$1"
    local container="$2"
    local seconds="$3"
    local elapsed=0
    while [ "$elapsed" -lt "$seconds" ]; do
        if curl -fsS --max-time 3 -o /dev/null "$url"; then
            return 0
        fi
        if [ "$(docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null || true)" != "true" ]; then
            return 1
        fi
        sleep 2
        elapsed=$((elapsed + 2))
    done
    return 1
}

sqlite_backup() {
    python3 - "$1" "$2" <<'PY'
import sqlite3
import sys

source, target = sys.argv[1], sys.argv[2]
src = sqlite3.connect(f"file:{source}?mode=ro", uri=True, timeout=30)
dst = sqlite3.connect(target)
with dst:
    src.backup(dst)
dst.close()
src.close()
PY
}

mkdir -p "$BASE_DIR" "$BACKUP_DIR"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    log "another deployment is already running; skipping"
    exit 0
fi

[ -f "$ENV_FILE" ] || { fail "missing $ENV_FILE"; exit 1; }
command -v docker >/dev/null || { fail "docker not found"; exit 1; }
command -v git >/dev/null || { fail "git not found"; exit 1; }
command -v curl >/dev/null || { fail "curl not found"; exit 1; }
command -v python3 >/dev/null || { fail "python3 not found"; exit 1; }

if [ ! -d "$REPO_DIR/.git" ]; then
    log "cloning $REPO_URL"
    git clone --branch "$BRANCH" --single-branch "$REPO_URL" "$REPO_DIR"
else
    git -C "$REPO_DIR" remote set-url origin "$REPO_URL"
fi

git -C "$REPO_DIR" fetch --depth=1 origin "$BRANCH"
TARGET_SHA="$(git -C "$REPO_DIR" rev-parse FETCH_HEAD)"
DEPLOYED_SHA="$(cat "$STATE_FILE" 2>/dev/null || true)"
FAILED_SHA="$(cat "$FAILED_FILE" 2>/dev/null || true)"

if [ "$TARGET_SHA" = "$FAILED_SHA" ] && [ "$FORCE" -ne 1 ]; then
    log "commit ${TARGET_SHA:0:12} previously failed; waiting for a new commit (use --force to retry)"
    exit 0
fi

if [ "$TARGET_SHA" = "$DEPLOYED_SHA" ] && [ "$FORCE" -ne 1 ] && container_healthy "$CONTAINER"; then
    exit 0
fi

FREE_MB="$(df -Pm "$BASE_DIR" | awk 'NR==2 {print $4}')"
if [ "$FREE_MB" -lt "$MIN_FREE_MB" ]; then
    fail "only ${FREE_MB}MB free on disk; need at least ${MIN_FREE_MB}MB"
    exit 1
fi

log "deploying ${TARGET_SHA:0:12} from $BRANCH"
git -C "$REPO_DIR" reset --hard "$TARGET_SHA"
docker build -t "$IMAGE" "$REPO_DIR"

# Smoke-test migrations and startup on a copy before touching production data.
WORK_DIR="$(mktemp -d "$BASE_DIR/stage.XXXXXX")"
mkdir -p "$WORK_DIR/data/media"
sqlite_backup "$DATA_DIR/db.sqlite3" "$WORK_DIR/data/db.sqlite3"
chown -R 10001:10001 "$WORK_DIR/data"

if docker inspect "$CANDIDATE_CONTAINER" >/dev/null 2>&1; then
    docker rm -f "$CANDIDATE_CONTAINER" >/dev/null 2>&1
fi
docker run -d --name "$CANDIDATE_CONTAINER" \
    --env-file "$ENV_FILE" \
    -e DJANGO_DATA_DIR=/stage \
    -e DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost \
    -p "127.0.0.1:${CANDIDATE_PORT}:5000" \
    -v "$WORK_DIR/data:/stage" \
    --log-driver json-file --log-opt max-size=10m --log-opt max-file=3 \
    "$IMAGE" >/dev/null
CANDIDATE_STARTED=1
if ! wait_for_http "http://127.0.0.1:${CANDIDATE_PORT}/blog/" "$CANDIDATE_CONTAINER" 60; then
    log "candidate container failed its smoke test; production was not changed"
    docker logs --tail 80 "$CANDIDATE_CONTAINER" >&2 || true
    fail "candidate smoke test failed"
    exit 1
fi
docker rm -f "$CANDIDATE_CONTAINER" >/dev/null
CANDIDATE_STARTED=0
rm -rf "$WORK_DIR"
WORK_DIR=""
log "candidate smoke test passed"

BACKUP_FILE="$BACKUP_DIR/db-$(date '+%Y%m%d-%H%M%S').sqlite3"
sqlite_backup "$DATA_DIR/db.sqlite3" "$BACKUP_FILE"
find "$BACKUP_DIR" -maxdepth 1 -type f -name 'db-*.sqlite3' -printf '%T@ %p\n' |
    sort -nr | tail -n +11 | cut -d' ' -f2- | xargs -r rm -f --
log "database backup written to $BACKUP_FILE"

if docker inspect "$ROLLBACK_CONTAINER" >/dev/null 2>&1; then
    docker rm -f "$ROLLBACK_CONTAINER" >/dev/null 2>&1
fi
OLD_STOPPED=1
docker stop -t 20 "$CONTAINER" >/dev/null
docker rename "$CONTAINER" "$ROLLBACK_CONTAINER"

docker run -d --name "$CONTAINER" \
    --restart unless-stopped \
    --env-file "$ENV_FILE" \
    -e DJANGO_DATA_DIR=/data \
    -p 5000:5000 \
    -v "$DATA_DIR:/data" \
    --log-driver json-file --log-opt max-size=10m --log-opt max-file=3 \
    "$IMAGE" >/dev/null
NEW_STARTED=1

if ! wait_for_http "http://127.0.0.1:5000/blog/" "$CONTAINER" 60; then
    log "new production container failed its health check; rolling back"
    docker logs --tail 80 "$CONTAINER" >&2 || true
    fail "production health check failed"
    exit 1
fi
log "new production container is healthy"

docker tag "$IMAGE" myblog:latest
NEW_STARTED=0
OLD_STOPPED=0
docker rm -f "$ROLLBACK_CONTAINER" >/dev/null 2>&1 || true
printf '%s\n' "$TARGET_SHA" > "$STATE_FILE"
rm -f "$FAILED_FILE"
docker image prune -f --filter 'dangling=true' >/dev/null 2>&1 || true
log "deployment of ${TARGET_SHA:0:12} completed successfully"
