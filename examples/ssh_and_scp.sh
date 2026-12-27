# packages: netcat-openbsd rsync
# second: server
# varies: /SHA256:[A-Za-z0-9+\/]{43}/
# varies: /AAAA[A-Za-z0-9+\/=]+/
# varies: /\d\d:\d\d(:\d\d)?/
# varies: /(?<=port )\d{5}|(?<=\]:)\d{5}/
# varies: /^\|.{17}\|$/
# varies: /(?<=after )\d+(?= ms)|(?<=^Connection )(closed|reset)(?= by)/
# varies: /(?<=Agent pid )\d+/
# varies: /(?<=\[)\d+(?=\])/
# varies: /[\d,.]+ bytes\/sec|speedup is [\d.,]+|sent [\d,]+ bytes +received [\d,]+ bytes/

# ssh asks its questions in the terminal. In the lab this small program shows and answers them.
cat <<'P' | sudo tee /usr/local/bin/askpass-lab
#!/bin/bash
case $1 in
    *yes/no*) echo "$1 yes" >&2; echo yes ;;
    *) echo "$1" >&2; echo sourdough ;;
esac
P
sudo chmod 755 /usr/local/bin/askpass-lab
export SSH_ASKPASS=/usr/local/bin/askpass-lab SSH_ASKPASS_REQUIRE=force
sudo ip addr add 192.168.50.66/24 dev enp0s4  # the robot
cd ~
mkdir -p site draft
echo "Fresh bread, 2 euros" > site/index.html
echo "body { color: brown }" > site/main.css
echo "Christmas cake, 9 euros" > draft/index.html
setsid -f python3 -m http.server -b 127.0.0.1 -d ~/draft 3000 > /dev/null 2>&1
