#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  printf 'Usage: bash %s SUBSCRIPTION_ID DNS_LABEL SSH_PUBLIC_KEY\n' "$0" >&2
  exit 1
fi

subscription=$1
dns_label=$2
ssh_public_key=$3
location="${AZURE_LOCATION:-westeurope}"
vm_size="${AZURE_VM_SIZE:-Standard_B2ls_v2}"
resource_group="ems-${dns_label}"
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

if [[ ! "$dns_label" =~ ^[a-z][a-z0-9-]{1,61}[a-z0-9]$ || ! -r "$ssh_public_key" ]]; then
  printf 'Provide a valid Azure DNS label and a readable SSH public key.\n' >&2
  exit 1
fi

read -r key_type _ < "$ssh_public_key"
if [[ "$key_type" != ssh-ed25519 && "$key_type" != ssh-rsa ]]; then
  printf 'Pass an Ed25519 or RSA public key, such as ~/.ssh/id_ed25519.pub.\n' >&2
  exit 1
fi
ssh-keygen -l -f "$ssh_public_key" >/dev/null

azure() {
  az "$@" --subscription "$subscription" --only-show-errors
}

azure account show --output none
azure group create --name "$resource_group" --location "$location" --output none
if ! azure network public-ip show --resource-group "$resource_group" --name ems-ip --output none 2>/dev/null; then
  azure network public-ip create --resource-group "$resource_group" --name ems-ip \
    --sku Standard --allocation-method Static --dns-name "$dns_label" --output none
fi
if ! azure network nsg show --resource-group "$resource_group" --name ems-nsg --output none 2>/dev/null; then
  azure network nsg create --resource-group "$resource_group" --name ems-nsg --output none
fi
azure network nsg rule create --resource-group "$resource_group" --nsg-name ems-nsg \
  --name ssh --priority 100 --access Allow --direction Inbound --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 22 --output none
azure network nsg rule create --resource-group "$resource_group" --nsg-name ems-nsg \
  --name web --priority 110 --access Allow --direction Inbound --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 80 443 --output none

vm_state=$(azure vm show --resource-group "$resource_group" --name ems-vm \
  --query provisioningState --output tsv 2>/dev/null || true)
if [[ -z "$vm_state" ]]; then
  azure vm create --resource-group "$resource_group" --name ems-vm \
    --location "$location" --size "$vm_size" --image Canonical:ubuntu-24_04-lts:server:latest \
    --authentication-type ssh --admin-username azureuser --ssh-key-values "$ssh_public_key" \
    --vnet-name ems-vnet --subnet ems-subnet --public-ip-address ems-ip --nsg ems-nsg --nsg-rule NONE \
    --storage-sku StandardSSD_LRS --os-disk-size-gb 32 --custom-data "$script_dir/azure-cloud-init.sh" \
    --output none
elif [[ "$vm_state" != Succeeded ]]; then
  printf 'The existing VM is in provisioning state %s.\n' "$vm_state" >&2
  exit 1
fi

public_host=$(azure network public-ip show --resource-group "$resource_group" --name ems-ip \
  --query dnsSettings.fqdn --output tsv)
printf 'Azure resource group: %s\nSWARM_SSH_HOST=%s\nEMS_PUBLIC_HOST=%s\nSWARM_SSH_USER=azureuser\n' \
  "$resource_group" "$public_host" "$public_host"
printf 'Wait for cloud-init on the VM before running the first release.\n'
