# packages: linux-perf sysstat
# varies: /\.service(; invocation ID: \w+)?/
# varies: /\d+(\.\d+)?/
sudo fallocate -l 1G /swapfile
sudo chmod 600 /swapfile
sudo mkswap -q /swapfile
sudo swapon /swapfile
sudo tee /usr/local/bin/import.py > /dev/null <<'EOF'
import time
data = bytearray(500 << 20)
while True:
    start = time.time()
    for page in range(0, len(data), 4096):
        data[page] = (data[page] + 1) % 256
    print(f"500 MB of records checked in {time.time() - start:.2f} s", flush=True)
    time.sleep(0.3)
EOF
sudo tee /etc/systemd/system/import.service > /dev/null <<'EOF'
[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/import.py
MemoryMax=300M
EOF
sudo systemctl daemon-reload
sleep 5
