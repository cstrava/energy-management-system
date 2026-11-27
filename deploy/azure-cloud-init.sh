#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y ca-certificates curl openssl
install -m 0755 -d /etc/apt/keyrings
curl --fail --silent --show-error --location --retry 4 \
  https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc

. /etc/os-release
cat > /etc/apt/sources.list.d/docker.sources <<APT
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
APT

apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io
systemctl enable --now docker
usermod -aG docker azureuser

if [[ "$(docker info --format '{{.Swarm.LocalNodeState}}')" == inactive ]]; then
  docker swarm init >/dev/null
fi

config_dir=/home/azureuser/.config/ems
install -d -m 0700 -o azureuser -g azureuser "$config_dir"
config_file="$config_dir/cloud.env"

if [[ ! -e "$config_file" ]]; then
  umask 077
  temporary=$(mktemp "$config_dir/cloud.env.XXXXXX")
  trap 'rm -f -- "$temporary"' EXIT
  printf 'POSTGRES_PASSWORD=%s\nJWT_SECRET=%s\nRABBITMQ_USER=ems\nRABBITMQ_PASSWORD=%s\nGEMINI_API_KEY=\n' \
    "$(openssl rand -hex 24)" "$(openssl rand -base64 32)" "$(openssl rand -hex 24)" > "$temporary"
  chown azureuser:azureuser "$temporary"
  mv -- "$temporary" "$config_file"
fi
