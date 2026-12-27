# packages: conntrack firewalld iptables netcat-openbsd nftables nmap tcpdump ufw
# second: server
# varies: /after \d+ ms|after \d+ milliseconds/
# varies: /(?<=sport=)\d+|(?<=dport=)\d{5}|(?<=SPT=)\d+/
# varies: /packets \d+ bytes \d+/
# varies: /(?<=tcp 6 )\d+/
# varies: /\d\d:\d\d:\d\d/
sudo systemctl disable --now firewalld ufw nftables
sudo nft flush ruleset
sudo ip addr add 192.168.50.11/24 dev enp0s4
mkdir /tmp/www
echo "firmware 1.7" > /tmp/www/index.html
sudo setsid -f python3 -u -m http.server -d /tmp/www 80 > /tmp/access.log 2>&1
