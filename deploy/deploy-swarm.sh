#!/usr/bin/env bash
set -euo pipefail

stack_file=$1
image_prefix=$2
image_tag=$3
public_host=$4
config_file="${HOME}/.config/ems/cloud.env"

if [[ ! -r "$config_file" ]]; then
  printf 'Create %s with the application secrets before deploying.\n' "$config_file" >&2
  exit 1
fi

set -a
source "$config_file"
set +a

: "${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in cloud.env}"
: "${RABBITMQ_PASSWORD:?Set RABBITMQ_PASSWORD in cloud.env}"
: "${JWT_SECRET:?Set JWT_SECRET in cloud.env}"
export RABBITMQ_USER="${RABBITMQ_USER:-ems}"

if [[ ! "$POSTGRES_PASSWORD" =~ ^[A-Za-z0-9_-]{24,}$ ||
      ! "$RABBITMQ_PASSWORD" =~ ^[A-Za-z0-9_-]{24,}$ ||
      ! "$RABBITMQ_USER" =~ ^[A-Za-z0-9_-]+$ ]]; then
  printf 'Use URL-safe database and RabbitMQ passwords of at least 24 characters.\n' >&2
  exit 1
fi

if ! decoded_length=$(printf '%s' "$JWT_SECRET" | base64 --decode | wc -c) ||
   (( decoded_length < 32 )); then
  printf 'JWT_SECRET must be a Base64-encoded key of at least 32 bytes.\n' >&2
  exit 1
fi

export EMS_STACK_NAME=ems
export EMS_IMAGE_PREFIX="$image_prefix"
export EMS_IMAGE_TAG="$image_tag"
export EMS_PUBLIC_HOST="$public_host"

if [[ "$(docker info --format '{{.Swarm.ControlAvailable}}')" != 'true' ]]; then
  printf 'The deployment user must have access to a Docker Swarm manager.\n' >&2
  exit 1
fi

docker stack config --compose-file "$stack_file" >/dev/null
if ! timeout 240 docker stack deploy --detach=false --with-registry-auth --compose-file "$stack_file" "$EMS_STACK_NAME"; then
  docker stack services "$EMS_STACK_NAME" >&2 || true
  docker stack ps --no-trunc "$EMS_STACK_NAME" >&2 || true
  exit 1
fi

docker stack services "$EMS_STACK_NAME"
test "$(docker stack services --filter name="${EMS_STACK_NAME}_monitoring-service" --format '{{.Replicas}}' "$EMS_STACK_NAME")" = '2/2'
