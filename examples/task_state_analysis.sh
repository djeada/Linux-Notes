# disks: 256M
# tty
# varies: /^\d{7,} \d+ \d+$/
# varies: /^ +\d+ (?=[A-Z]( |$))/
# varies: /^\d+\.\d+ \d+\.\d+ .*/
# varies: /(avg\d+|total)=[\d.]+/
# varies: /^%Cpu.*/
# varies: /^\d+ %$/
# varies: /\b[5-9]\d\d\b|\b1[0-9]\d\d\b/
sudo mkfs.ext4 -q /dev/vdb
sudo mkdir /srv/data
sudo mount /dev/vdb /srv/data
sudo chown ada: /srv/data
head -c 100M /dev/urandom > /srv/data/table
sudo tee /usr/local/bin/app.py > /dev/null <<'EOF'
import ctypes, fcntl, mmap, os, random, time

def worker(number):
    ctypes.CDLL(None).prctl(15, b"worker")
    random.seed(number)
    table = os.open("/srv/data/table", os.O_RDONLY | os.O_DIRECT)
    lock = os.open("/srv/data/lock", os.O_WRONLY | os.O_CREAT)
    page = mmap.mmap(-1, 4096)
    while True:
        end = time.thread_time() + 0.03
        while time.thread_time() < end:
            pass
        fcntl.flock(lock, fcntl.LOCK_EX)
        os.preadv(table, [page], 4096 * random.randrange(25000))
        fcntl.flock(lock, fcntl.LOCK_UN)

for number in range(3):
    if os.fork() == 0:
        worker(number)
os.wait()
EOF
sudo tee /etc/systemd/system/app.service > /dev/null <<'EOF'
[Service]
User=ada
ExecStart=/usr/bin/python3 /usr/local/bin/app.py
IOReadIOPSMax=/dev/vdb 10
EOF
sudo systemctl daemon-reload
