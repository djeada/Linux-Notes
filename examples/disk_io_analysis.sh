# packages: fio iotop sysstat
# memory: 2048
# varies: /\d+m[\d.]+s/
# varies: /IOPS=.*/
# varies: /copied, [\d.]+ s, [\d.]+ [MG]B.s/
# varies: /^[\d.]+ s for .*/
# varies: /^\[\d\] \d+/
# varies: /^(slow|fast) +\d.*/
# varies: /^ +[\d.]+ +[\d.]+ +[\d.]+ +[\d.]+ +[\d.]+ +[\d.]+$/
# varies: /^ *\d+ be.4 ada +[\d.]+ K/
# varies: /[\d.]+ % fio/
# varies: /^Average: +1000 +\d+ +[\d.]+/
# varies: /\d+  fio$/
# varies: /^ *\d+ Ds/
# varies: /^Dirty: .*/
# Two imitated disks, whose speed does not depend on the computer below them:
#   /dev/slow  one request at a time, 5 ms each, as fast as a good hard disk
#   /dev/fast  up to 32 requests at the same time, 0.1 ms each, like a simple SSD
sudo modprobe null_blk nr_devices=0
imitate() {
    sudo mkdir "/sys/kernel/config/nullb/$1"
    for option in memory_backed=1 irqmode=2 blocksize=4096 submit_queues=1 "${@:2}" power=1; do
        echo "${option#*=}" | sudo tee "/sys/kernel/config/nullb/$1/${option%=*}"
    done
}
imitate slow size=600 completion_nsec=5000000 hw_queue_depth=1
imitate fast size=300 completion_nsec=100000 hw_queue_depth=32
sudo udevadm settle
sudo mkfs.ext4 -q -E lazy_itable_init=0,lazy_journal_init=0 /dev/slow
sudo mkdir /srv/data
sudo mount /dev/slow /srv/data
sudo chown ada: /srv/data /dev/fast
sudo sysctl kernel.task_delayacct=1
