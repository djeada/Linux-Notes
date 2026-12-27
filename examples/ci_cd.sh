# packages: nginx shellcheck
# second: server
# varies: /in \d+\.\d{3}s/
# varies: /\d\d:\d\d(:\d\d)?/
sudo systemctl disable --now nginx  # only the measurement for the figure needs it
curl -s --retry 9 --retry-connrefused http://server:9999/id_ed25519 -o ~/.ssh/id_ed25519
chmod 600 ~/.ssh/id_ed25519
echo "server $(curl -s http://server:9999/host.pub)" > ~/.ssh/known_hosts
git config --global user.name Ada
git config --global user.email ada@example.org
git config --global init.defaultBranch main
export GIT_AUTHOR_DATE="2026-12-28T09:00:00Z" GIT_COMMITTER_DATE="2026-12-28T09:00:00Z"  # for equal hashes
mkdir -p shop/ci
cd shop
git init -q
echo __pycache__/ > .gitignore
cat > shop.py <<'PY'
"""The shop: /price/7 says what seven loaves cost."""

import http.server

PRICE = 250  # cents


def total(loaves):
    """Every sixth loaf is free."""
    return PRICE * (loaves - loaves // 6)


class Shop(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        answer = "open"
        if self.path.startswith("/price/"):
            answer = f"{total(int(self.path[7:])) / 100:.2f} euros"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"{answer}\n".encode())


if __name__ == "__main__":
    http.server.HTTPServer(("", 8000), Shop).serve_forever()
PY
cat > test_shop.py <<'PY'
import unittest

import shop


class Prices(unittest.TestCase):
    def test_one(self):
        self.assertEqual(shop.total(1), 250)

    def test_the_sixth_is_free(self):
        self.assertEqual(shop.total(6), 1250)
PY
cat > ci/check.sh <<'SH'
#!/bin/bash
set -euo pipefail
shellcheck ci/*.sh
python3 -m unittest
SH
cat > ci/build.sh <<'SH'
#!/bin/bash
# Pack the commit into one file. This file and nothing else goes to the servers.
set -euo pipefail
version=shop-$(git rev-parse --short=8 HEAD)
git archive --prefix="$version/" -o "$version.tar.gz" HEAD
sha256sum "$version.tar.gz"
SH
cat > ci/deploy.sh <<'SH'
#!/bin/bash
# Copy the package to the server and let switch.sh do the rest there.
set -euo pipefail
host=${1:-deploy@server}
package=$(echo shop-*.tar.gz)
scp -q "$package" "$host:/srv/shop/releases/"
ssh "$host" bash -s -- "${package%.tar.gz}" < ci/switch.sh
SH
cat > ci/switch.sh <<'SH'
#!/bin/bash
# Runs on the server: unpack the new version beside the old one, switch to it,
# ask it a question, and switch back if it does not answer.
set -euo pipefail
cd /srv/shop
old=$(readlink current || true)
new=releases/$1
tar -xzf "$new.tar.gz" -C releases

switch() {
    ln -sfn "$1" current
    sudo systemctl restart shop
}

switch "$new"
if curl -sf --retry 4 --retry-delay 1 --retry-connrefused http://localhost:8000/health > /dev/null; then
    echo "$1 is running"
else
    echo "$1 does not answer, back to $old"
    switch "$old"
    exit 1
fi
SH
chmod +x ci/*.sh
