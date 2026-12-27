# packages: busybox-static cron docker-compose podman python3-venv
# varies: time
# varies: /proc.\d+.environ/
sudo localedef -i en_US -f UTF-8 en_US.UTF-8
export PATH=/usr/local/bin:/usr/bin:/bin
mkdir base work
cp /usr/bin/busybox base/
printf 'FROM scratch\nCOPY busybox /bin/busybox\nRUN ["/bin/busybox","--install","-s","/bin"]\nENV PATH=/bin\n' > base/Dockerfile
podman build -q -t tiny base
rm -r base
mkdir -p bin tools
printf '#!/bin/sh\necho "version 1"\n' > tools/greet
printf '#!/bin/sh\necho "version 2"\n' > bin/greet
chmod +x bin/greet tools/greet
cd work
