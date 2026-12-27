# distro: alma
# packages: nginx setools-console setroubleshoot-server
# varies: /(?<=pid=)\d+|(?<=ino=)\d+|(?<=audit\()[\d.]+:\d+/
# varies: /\d\d:\d\d(:\d\d)?/
# varies: /\d{4}\/\d\d\/\d\d .*\d+#\d+: \*\d+/
# varies: /^\S+:\S+ +\d+(?= \?)/
# A web server with three kinds of content: files, a program on port 5000, and a report.
cd ~
echo "127.0.0.1 shop" | sudo tee -a /etc/hosts
cat <<'END' | sudo tee /etc/nginx/conf.d/shop.conf
server {
    listen 80;
    server_name shop;
    root /srv/shop;
    location /api/ {
        proxy_pass http://127.0.0.1:5000/;
    }
    location /today {
        alias /var/log/bakery;
    }
}
END
mkdir /tmp/api
echo '{"bread": 12, "cake": 3}' > /tmp/api/stock
setsid -f python3 -m http.server -b 127.0.0.1 -d /tmp/api 5000 > /dev/null 2>&1
echo "today: 12 loaves" | sudo tee /var/log/bakery
