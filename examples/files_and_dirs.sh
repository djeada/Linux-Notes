# packages: rsync file
# varies: time
# varies: /sent [\d,]+ bytes +received [\d,]+ bytes +[\d,.]+ bytes.sec/
# varies: /speedup is [\d,.]+( \(DRY RUN\))?/
mkdir -p card trips/2026/lisbon
i=0
for number in 0101 0102 0103 0104 0105 0106 0107 0108; do
    i=$((i + 1))
    { printf '\377\330\377\340\000\020JFIF\000\001\001\001\000H\000H\000\000\377\333'; head -c $((1700000 + i * 173513)) /dev/urandom; } > card/IMG_$number.jpg
    touch -d "2026-12-$((18 + i / 3)) 1$i:2$i" card/IMG_$number.jpg
done
head -c 9400000 /dev/urandom > card/MOV_0109.mp4
touch -d "2026-12-21 20:05" card/MOV_0109.mp4
touch -d "2026-12-18 09:00" card/.nomedia
{ echo "day,place,km"; for i in $(seq 1 60); do echo "$i,stop$i,$((i * 37 % 23))"; done; } > trips/2026/route.csv
echo "Pasteis de Belem, go early" > trips/2026/lisbon/notes.txt
touch -d "2026-12-19 22:10" trips/2026/lisbon/notes.txt trips/2026/route.csv
touch -d "2026-12-21 20:05" card
