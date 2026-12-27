# packages: age cryptsetup gnupg openssl xxd
# disks: 256M
# memory: 2048
# varies: /\b[0-9A-F]{40}\b/
# varies: /\bage1[0-9a-z]{58}\b/
# varies: /\b[0-9A-F]{16}\b/
# varies: /\b[0-9A-F]{4}( +[0-9A-F]{4}){9}\b/
# varies: /\d\d:\d\d(:\d\d)?/
# varies: /^[0-9A-Za-z+\/=]{40,64}$/
# varies: /(?<=offset )\d+/
# varies: /^\s+([0-9a-f]{2} ){10,16}$/
# varies: /\b[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}\b/
# varies: /(?<=Iterations: )\d+|(?<=Time cost:  )\d+|(?<=Memory:     )\d+/
# varies: /(?<=^00000010: ).*|(?<=^00000000: 5361 6c74 6564 5f5f ).*|(?<=^000000[23]0: ).*/

# gpg asks for passphrases in a window of its own. In the lab this small program answers it.
cat <<'P' | sudo tee /usr/local/bin/pinentry-lab
#!/bin/bash
echo "OK ready"
while read -r command _; do
    [[ $command == GETPIN ]] && echo "D sourdough"
    echo OK
    [[ $command == BYE ]] && exit
done
P
sudo chmod 755 /usr/local/bin/pinentry-lab
sudo useradd -m -s /bin/bash ben
for user in ada ben; do
    sudo -iu $user mkdir -m 700 .gnupg
    echo "pinentry-program /usr/local/bin/pinentry-lab" | sudo -iu $user tee .gnupg/gpg-agent.conf
    printf 'batch\nyes\n' | sudo -iu $user tee .gnupg/gpg.conf  # no questions
done
sudo -iu ben gpg --quick-generate-key 'Ben Sum <ben@numbers.example>'
sudo -iu ben gpg --armor --export ben > ~/ben.asc
echo "127.0.0.1 shop.example www.shop.example" | sudo tee -a /etc/hosts
cd ~
printf 'Cleo  1200 EUR\nDan   1000 EUR\n' > pay.txt
