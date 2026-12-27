# packages: lsof netcat-openbsd nftables nmap tcpdump
# second: server
# varies: /(?<=pid=)\d+/
# varies: /(?<=192\.168\.50\.10:)\d{5}/
# varies: /(?<=[\d)]\.)\d{5}(?= >|:)/
# varies: /[\d.]+s latency|in [\d.]+ seconds/
# varies: /^(python3|sshd) +\d+/
# varies: /IPv4 +\d+/
# varies: /after \d+ ms/
# varies: /\d\d:\d\d UTC/
