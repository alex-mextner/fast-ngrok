#!/usr/bin/env bash
# The host check precedes publishing because a published version cannot be undone here.
set -euo pipefail

if [[ ! ${DEPLOY_HOST-} =~ ^[[:alnum:]][[:alnum:]_.-]*$ ]]; then
  printf '%s\n' 'Set DEPLOY_HOST to a trusted SSH hostname or alias before deploying.' >&2
  exit 2
fi

ssh_command=(ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes
  -o ForwardAgent=no -o ClearAllForwardings=yes "root@$DEPLOY_HOST")
"${ssh_command[@]}" true

npm version patch
npm publish
git push
printf '%s\n' 'Waiting for the release to become available...'
sleep 10
bun update --global fast-ngrok
fast-ngrok --version
"${ssh_command[@]}" "/root/.bun/bin/bun update --global fast-ngrok && export PATH=\"/root/.bun/bin:\$PATH\" && /root/.bun/bin/fast-ngrok update-service"
