# packages: ldap-utils libnss-sss libpam-sss openssl slapd sssd-ldap sssd-tools tcpdump
# second: server
# varies: time
# varies: /(?<=\{SSHA\})\S+/
# The packages are the same on both machines, so the directory service has to go from this one.
sudo systemctl disable --now slapd
sudo systemctl stop sssd
cd ~
for try in 1 2 3 4 5 6 7 8 9 10; do
    curl -sf http://server:8000/ca.crt > ca.crt && break
    sleep 1
done
