#!/usr/bin/env bash
set -euo pipefail

deploy_root=${1:?Expected deployment directory}
release_dir=${2:?Expected release directory}
release_tag=${3:?Expected commit SHA}
[[ "$release_tag" =~ ^[a-f0-9]{40}$ ]]
exec 9>"$deploy_root/release.lock"
flock 9

compose() {
  local directory=$1 tag=$2
  shift 2
  RELEASE_TAG="$tag" docker compose --env-file "$deploy_root/.env" \
    --project-name nailtale --file "$directory/docker-compose.yml" "$@"
}

smoke() {
  local web_addr admin_addr url attempt
  web_addr=$(compose "$1" "$2" port web 80) || return
  admin_addr=$(compose "$1" "$2" port admin 80) || return
  for url in "http://$web_addr/" "http://$web_addr/api/v1/colors" "http://$admin_addr/"; do
    for attempt in {1..8}; do
      if curl --fail --silent --show-error --max-time 5 "$url" >/dev/null; then
        break
      fi
      if (( attempt == 8 )); then return 1; fi
      sleep 2
    done
  done
}

previous=
previous_tag=
if [[ -L "$deploy_root/current" ]]; then
  previous=$(readlink -f "$deploy_root/current")
  previous_tag=$(<"$previous/commit.sha")
  [[ "$previous_tag" =~ ^[a-f0-9]{40}$ ]]
fi

compose "$release_dir" "$release_tag" config --quiet
compose "$release_dir" "$release_tag" build --pull api
compose "$release_dir" "$release_tag" build --pull web
compose "$release_dir" "$release_tag" build --pull admin
# Capture the existing MySQL data before the first Alembic rollout.
if [[ -n "$previous" && ! -f "$previous/backend/migrations/versions/s203.py" ]]; then
  (
    umask 077
    mkdir -p "$deploy_root/backups"
    snapshot=$(mktemp "$deploy_root/backups/pre-s203-${release_tag:0:12}.XXXXXX")
    compose "$previous" "$previous_tag" exec -T mysql sh -ec '
      MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --quick --no-tablespaces --set-gtid-purged=OFF "$MYSQL_DATABASE"
    ' | gzip -c > "$snapshot"
    gzip -t "$snapshot"
    gzip -dc "$snapshot" | grep '^CREATE TABLE ' > /dev/null
    mv "$snapshot" "$snapshot.sql.gz"
    echo 'Pre-migration MySQL backup verified'
  )
fi
printf '%s\n' "$release_tag" > "$release_dir/commit.sha"
if compose "$release_dir" "$release_tag" up --detach --no-build --wait --wait-timeout 180 &&
  smoke "$release_dir" "$release_tag"; then
  ln -s "$release_dir" "$release_dir/current-link"
  mv -Tf "$release_dir/current-link" "$deploy_root/current"
  printf 'Released %s\n' "$release_tag"
  exit 0
fi

if [[ -n "$previous" ]]; then
  echo 'Release failed. Restoring the previous application version.' >&2
  compose "$previous" "$previous_tag" up --detach --no-build --wait --wait-timeout 180
  smoke "$previous" "$previous_tag"
else
  compose "$release_dir" "$release_tag" stop web admin api
fi
exit 1
