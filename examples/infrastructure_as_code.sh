# packages: ansible ansible-lint
# memory: 2048
# second: server
# varies: /\/home\/ada\/\.ansible\/tmp\/\S+/
# varies: /"result": ".*"/
# varies: /^[0-9a-f]{80}$/
curl -s --retry 9 --retry-connrefused http://server:9999/id_ed25519 -o ~/.ssh/id_ed25519
chmod 600 ~/.ssh/id_ed25519
echo "server $(curl -s http://server:9999/host.pub)" > ~/.ssh/known_hosts
export ANSIBLE_NOCOLOR=1 ANSIBLE_NOCOWS=1
version=1.13.13
curl -sfL https://github.com/opentofu/opentofu/releases/download/v$version/tofu_${version}_linux_amd64.tar.gz |
    sudo tar -xz -C /usr/local/bin tofu
mkdir -p shop/templates
cat > shop/inventory.ini <<'END'
[shops]
server

[all:vars]
ansible_python_interpreter=/usr/bin/python3
END
cat > shop/site.yml <<'END'
- name: Set up the web shop
  hosts: shops
  become: true
  vars:
    offer: Fresh bread
  tasks:
    - name: The web server is installed
      ansible.builtin.apt:
        name: nginx
        state: present
        update_cache: true
        cache_valid_time: 86400

    - name: Ben can log in
      ansible.builtin.user:
        name: ben
        shell: /bin/bash

    - name: Ben has a directory for the pages
      ansible.builtin.file:
        path: /srv/shop
        state: directory
        owner: ben
        mode: "0755"

    - name: The front page is there
      ansible.builtin.template:
        src: index.html.j2
        dest: /srv/shop/index.html
        owner: ben
        mode: "0644"

    - name: The web server knows the shop
      ansible.builtin.template:
        src: shop.conf.j2
        dest: /etc/nginx/sites-enabled/default
        mode: "0644"
        follow: true
      notify: Reload the web server

    - name: The oven has a name
      ansible.builtin.lineinfile:
        path: /etc/hosts
        line: 192.168.50.30 oven

    - name: The web server runs, also after a restart
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true

  handlers:
    - name: Reload the web server
      ansible.builtin.service:
        name: nginx
        state: reloaded
END
cat > shop/templates/index.html.j2 <<'END'
{{ offer }} from {{ ansible_facts.hostname }}
END
cat > shop/templates/shop.conf.j2 <<'END'
server {
    listen 80;
    root /srv/shop;
}
END
