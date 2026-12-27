# packages: gnupg podman
# clock: real
# varies: time
# varies: /\d{4}-\d\d-\d\d/
# varies: /\d+ (files and directories|Packages)/
# varies: /\b\d{8}\b/
# varies: /[\d.]+-[\d.]+el10\w*(\.\d+)?/
# varies: /\d+ (seconds|minutes|hours|days|weeks|months) ago/
# varies: /\b[0-9a-f]{40,64}\b/
# apt without a terminal: no progress display and no warning about scripts
printf 'Apt::Cmd::Disable-Script-Warning "1";\nDpkg::Use-Pty "0";\nquiet "1";\n' | sudo tee /etc/apt/apt.conf.d/99lab
echo 'debconf debconf/frontend select Noninteractive' | sudo debconf-set-selections
sudo apt-get -qq update
sudo podman pull -q docker.io/library/almalinux:10
