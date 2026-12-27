# A user with a password, a page of orders that only the server itself can see, and behind
# the server the machine "vault" (a network namespace with its own ssh server).
echo 'ada:sourdough' | sudo chpasswd
echo 'PasswordAuthentication yes' | sudo tee /etc/ssh/sshd_config.d/50-cloud-init.conf
sudo rm /etc/ssh/ssh_host_*  # new ones, which carry the name of this machine
sudo ssh-keygen -A
sudo systemctl restart ssh
mkdir ~/orders
echo "17 orders today" > ~/orders/index.html
setsid -f python3 -m http.server -b 127.0.0.1 -d ~/orders 8080 > /dev/null 2>&1

sudo ssh-keygen -q -t ed25519 -N '' -C root@vault -f /etc/ssh/vault_key
sudo ip netns add vault
sudo ip link add vault0 type veth peer name eth0 netns vault
sudo ip addr add 10.30.0.1/24 dev vault0
sudo ip link set vault0 up
vault() { sudo ip netns exec vault "$@"; }
vault ip link set lo up
vault ip addr add 10.30.0.5/24 dev eth0
vault ip link set eth0 up
vault unshare --uts bash -c 'hostname vault; setsid -f /usr/sbin/sshd -h /etc/ssh/vault_key -o PidFile=/run/sshd-vault.pid'
echo "10.30.0.5 vault" | sudo tee -a /etc/hosts
