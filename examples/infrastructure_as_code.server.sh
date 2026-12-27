# The key of Ada is made here and fetched by the other machine.
mkdir ~/key
ssh-keygen -q -t ed25519 -N '' -C ada -f ~/key/id_ed25519
cat ~/key/id_ed25519.pub >> ~/.ssh/authorized_keys
cat /etc/ssh/ssh_host_ed25519_key.pub > ~/key/host.pub
setsid -f python3 -m http.server -d ~/key 9999 > /dev/null 2>&1
