# packages: netcat-openbsd nfs-common nfs-kernel-server nftables tcpdump
# second: server
# varies: /(mountd|nlockmgr|status) \d+/
# varies: /Dec 28 +(\d\d:\d\d|\d{4})/
# varies: /bash: +\d+ Killed/
