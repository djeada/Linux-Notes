# The other side of the exam: a package repository, a Flatpak repository, home directories over NFS, and the time.
sudo bash <<'ROOT'
cd /root
mkdir -p rpm /var/www/html/rpm
cat > rpm/bakery-tools.spec <<'END'
Name: bakery-tools
Version: 1.2
Release: 1
Summary: Small tools for the bakery
License: MIT
BuildArch: noarch
%description
A calculator for dough.
%install
mkdir -p %{buildroot}/usr/bin
printf '#!/bin/sh\necho "$(( $1 * 65 / 100 )) g of water"\n' > %{buildroot}/usr/bin/dough
chmod 755 %{buildroot}/usr/bin/dough
%files
/usr/bin/dough
END
rpmbuild -bb --quiet --define "_rpmdir /var/www/html/rpm" rpm/bakery-tools.spec
createrepo_c -q /var/www/html/rpm

# A Flatpak runtime with nothing but bash, and an application of one line
mkdir -p rt/usr/bin rt/usr/lib64 rt/usr/etc app/files/bin app/export
cp /usr/bin/bash rt/usr/bin/bash
ln -s bash rt/usr/bin/sh
cp /usr/sbin/ldconfig rt/usr/bin/
mkdir -p rt/usr/lib/locale
cp -r /usr/lib/locale/C.utf8 rt/usr/lib/locale/
for lib in $(ldd /usr/bin/bash | grep -o '/lib64/[^ ]*'); do cp -L "$lib" rt/usr/lib64/; done
printf '[Runtime]\nname=org.example.Platform\nruntime=org.example.Platform/x86_64/1\nsdk=org.example.Platform/x86_64/1\n' > rt/metadata
printf '[Application]\nname=org.example.Oven\nruntime=org.example.Platform/x86_64/1\nsdk=org.example.Platform/x86_64/1\ncommand=oven\n' > app/metadata
printf '#!/bin/sh\necho "The oven is at 230 degrees."\n' > app/files/bin/oven
chmod 755 app/files/bin/oven
flatpak build-export --runtime --files=usr /var/www/html/flatpak rt 1
flatpak build-export /var/www/html/flatpak app 1
flatpak build-update-repo /var/www/html/flatpak
restorecon -R /var/www/html

mkdir -p /srv/homes/ada
echo "Monday: rye, spelt" > /srv/homes/ada/plan.txt
chown -R ada: /srv/homes/ada
echo '/srv/homes 192.168.50.0/24(rw)' > /etc/exports.d/homes.exports
sed -i '/^pool/d' /etc/chrony.conf
printf 'allow 192.168.50.0/24\nlocal stratum 8\n' >> /etc/chrony.conf
systemctl disable --now firewalld
systemctl enable --now httpd nfs-server chronyd

echo 'ada:sourdough' | chpasswd
echo 'PasswordAuthentication yes' > /etc/ssh/sshd_config.d/10-lab.conf
systemctl reload sshd
ROOT
