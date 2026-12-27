# packages: cron fish ksh93u+m tcsh tmux zsh
# tty
# varies: time
# varies: /^ +\d+ +\d+ pts/
ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys
printf 'Host localhost\n  StrictHostKeyChecking no\n  LogLevel ERROR\n' > ~/.ssh/config
chmod 600 ~/.ssh/config
echo "alias ll='ls -lh'" >> ~/.bashrc
mkdir notes
echo "buy milk" > notes/list.txt
cd notes
