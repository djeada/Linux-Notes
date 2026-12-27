# The router "server" and, behind it, the machine "shop" (a network namespace).
sudo nmcli con up lan
sudo nmcli con del "Wired connection 1"
sudo ip netns add shop
sudo ip link add shop0 address 52:54:00:00:00:21 type veth peer name eth0 netns shop address 52:54:00:00:00:80
sudo ip addr add 10.20.0.1/24 dev shop0
sudo ip link set shop0 up
shop="sudo ip netns exec shop"
$shop ip link set lo up
$shop ip addr add 10.20.0.80/24 dev eth0
$shop ip link set eth0 up
$shop ip route add default via 10.20.0.1
mkdir /tmp/www
echo "Fresh bread, 2 euros" > /tmp/www/index.html
$shop setsid -f python3 -m http.server -d /tmp/www 80 > /dev/null 2>&1

# DNS and DHCP for the office network
cat <<'C' | sudo tee /etc/dnsmasq.conf
listen-address=192.168.50.20
bind-interfaces
no-resolv
no-hosts
no-ping
local=/example/
local-ttl=300
host-record=shop.example,10.20.0.80
host-record=server.example,192.168.50.20
dhcp-range=192.168.50.100,192.168.50.150,1h
dhcp-option=option:router
dhcp-option=option:dns-server,192.168.50.20
dhcp-option=option:domain-search,example
dhcp-option=option:classless-static-route,10.20.0.0/24,192.168.50.20
C
sudo touch /var/log/dnsmasq.log
sudo chmod 644 /var/log/dnsmasq.log
sudo dnsmasq --log-facility=/var/log/dnsmasq.log
cd ~
