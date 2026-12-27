mkdir /tmp/www
echo "Fresh bread, 2 euros" > /tmp/www/index.html
# a database that a firewall hides from the other machine
sudo nft add table inet filter
sudo nft 'add chain inet filter input { type filter hook input priority filter; }'
sudo nft add rule inet filter input iifname != lo tcp dport 5432 drop
cd /tmp/www
