# A directory for the bakery with two people and two groups, and a certificate for the server,
# signed by the bakery's own authority. TLS is not switched on yet, the note does that.
printf '%s\n' 'slapd slapd/domain string bakery.example' 'slapd shared/organization string Bakery' \
    'slapd slapd/password1 password sourdough' 'slapd slapd/password2 password sourdough' | sudo debconf-set-selections
sudo dpkg-reconfigure -f noninteractive slapd

cat > /tmp/bakery.ldif <<'EOF'
dn: ou=people,dc=bakery,dc=example
objectClass: organizationalUnit
ou: people

dn: ou=groups,dc=bakery,dc=example
objectClass: organizationalUnit
ou: groups

dn: uid=ben,ou=people,dc=bakery,dc=example
objectClass: inetOrgPerson
objectClass: posixAccount
uid: ben
cn: Ben Flour
sn: Flour
mail: ben@bakery.example
uidNumber: 5002
gidNumber: 5000
homeDirectory: /home/ben
loginShell: /bin/bash

dn: uid=cleo,ou=people,dc=bakery,dc=example
objectClass: inetOrgPerson
objectClass: posixAccount
uid: cleo
cn: Cleo Rye
sn: Rye
mail: cleo@bakery.example
telephoneNumber: +49 30 555 0142
uidNumber: 5001
gidNumber: 5000
homeDirectory: /home/cleo
loginShell: /bin/bash

dn: cn=staff,ou=groups,dc=bakery,dc=example
objectClass: posixGroup
cn: staff
gidNumber: 5000

dn: cn=bakers,ou=groups,dc=bakery,dc=example
objectClass: posixGroup
cn: bakers
gidNumber: 5010
memberUid: cleo
EOF
ldapadd -x -D cn=admin,dc=bakery,dc=example -w sourdough -f /tmp/bakery.ldif
ldappasswd -x -D cn=admin,dc=bakery,dc=example -w sourdough -s wheat-bun-2 uid=ben,ou=people,dc=bakery,dc=example

mkdir /tmp/ca && cd /tmp/ca
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -keyout ca.key -out ca.crt -days 3650 -subj "/CN=Bakery CA"
openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -keyout server.key -out server.csr -subj "/CN=server" -addext "subjectAltName=DNS:server"
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -days 365 -copy_extensions copy -out server.crt
sudo install -d /etc/ldap/tls
sudo install -o openldap -m 600 server.key /etc/ldap/tls/
sudo install -m 644 server.crt /etc/ldap/tls/
mkdir public && cp ca.crt public/
setsid -f python3 -m http.server -d public 8000 > /dev/null 2>&1
cd ~
