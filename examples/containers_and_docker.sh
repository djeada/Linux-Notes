# packages: busybox-static docker-buildx docker-cli docker-compose docker.io podman
# memory: 2048
# varies: /^ *\d+ (root|ada) +/
# varies: /^[0-9a-f]{12,64}$/
# varies: /127\.0\.0\.11:\d+/
# varies: /veth\w+@if\d+/
# varies: /\b([0-9a-f]{2}:){5}[0-9a-f]{2}\b/
# varies: /net:\[\d+\]/
# varies: /\d\d:\d\d:\d\d/
# varies: /DONE \d+\.\ds/
# varies: /Up \d+ seconds?|Up Less than a second/
echo '{"registry-mirrors": ["https://mirror.gcr.io"]}' | sudo tee /etc/docker/daemon.json
sudo systemctl restart docker
sudo chmod 666 /var/run/docker.sock  # like the group docker, without a new login
docker pull -q alpine:3.22
docker pull -q python:3.13-slim
docker pull -q nginx:1.28-alpine
docker pull -q redis:8-alpine
podman pull -q docker.io/library/alpine:3.22
mkdir -p tiny/bin tiny/proc shop
cp /usr/bin/busybox tiny/bin/
for name in cat hostname ls ps sh; do ln -s busybox tiny/bin/$name; done
printf 'flask==3.1.2\nredis==7.0.1\n' > shop/requirements.txt
cat > shop/shop.py <<'PY'
import flask
import redis

app = flask.Flask(__name__)
store = redis.Redis(host="store")


@app.get("/")
def page():
    return f"Fresh bread. You are visitor {store.incr('visits')}.\n"
PY
