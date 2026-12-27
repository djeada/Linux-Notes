# packages: bind9-dnsutils busybox dnsmasq-base ethtool netcat-openbsd network-manager tcpdump traceroute
# second: server
# varies: /fe80::[0-9a-f:]+/
# varies: /[\d.]+(\/[\d.]+)* ?ms/
# varies: /\b0\.\d{6}\b/
# varies: /(?<=\d)\.\d{5}\b/
# varies: /UDP, length \d+/
sudo nmcli con up lan
sudo nmcli con del "Wired connection 1"
