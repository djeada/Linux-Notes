# A web page, a "database" and, behind the server, the machine "printer" (a network namespace).
sudo systemctl disable --now firewalld ufw nftables
sudo nft flush ruleset
mkdir /tmp/www /tmp/db /tmp/printer
echo "Fresh bread, 2 euros" > /tmp/www/index.html
echo "all our customers" > /tmp/db/index.html
echo "printer: ready" > /tmp/printer/index.html
sudo setsid -f python3 -m http.server -d /tmp/www 80 > /dev/null 2>&1
setsid -f python3 -m http.server -d /tmp/db 5432 > /dev/null 2>&1

sudo ip netns add printer
sudo ip link add printer0 type veth peer name eth0 netns printer
sudo ip addr add 10.30.0.1/24 dev printer0
sudo ip link set printer0 up
printer() { sudo ip netns exec printer "$@"; }
printer ip link set lo up
printer ip addr add 10.30.0.5/24 dev eth0
printer ip link set eth0 up
printer ip route add default via 10.30.0.1
printer setsid -f python3 -m http.server -d /tmp/printer 80 > /dev/null 2>&1
sudo sysctl -w net.ipv4.ip_forward=1
