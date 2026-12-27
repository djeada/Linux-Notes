# On Debian 13, nfsdcld keeps two processors busy as long as nfs-server is stopped, so stop both together.
sudo mkdir -p /etc/systemd/system/nfsdcld.service.d
printf '[Unit]\nPartOf=nfs-server.service\n' | sudo tee /etc/systemd/system/nfsdcld.service.d/stop.conf
sudo systemctl daemon-reload
