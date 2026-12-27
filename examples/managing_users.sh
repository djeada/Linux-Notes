# varies: time
# varies: /\$y\$[^:]+/
# varies: /^\d+(?= sleep)|(?<=process )\d+/
# A small service for the sudo rule, and a key pair for logging in as cleo
cat <<'EOF' | sudo tee /etc/systemd/system/oven.service
[Unit]
Description=Oven
[Service]
ExecStart=/usr/bin/sleep infinity
EOF
sudo systemctl daemon-reload
sudo systemctl start oven
ssh-keygen -q -t ed25519 -N '' -f ~/cleo_key
ssh-keyscan -t ed25519 localhost > ~/.ssh/known_hosts
