# varies: time
# varies: /[A-Z][a-z]{2} [A-Z][a-z]{2} [ \d]\d (?=.*UTC)/
# Bash records and expands only lines that are typed, and the runner feeds them from a file.
# This function does both with Bash's own means: "history -p" replaces !! and ^old^new as the
# keyboard would, and "history -s" adds the line to the list.
function . {
    local line  # and $? is kept, because the runner uses commands of its own in between
    line=$(history -p "$(<"$1")") || return
    [[ $line == "$(<"$1")" ]] || printf '%s\n' "$line"
    history -s "$line"
    (exit "${__status:-0}")
    eval "$line"
    __status=$?
}
mkdir -p garden/photos
cat > garden/seeds.txt <<'EOF'
tomato   sow in March   harvest from July
carrot   sow in April   harvest from July
bean     sow in May     harvest from August
pumpkin  sow in May     harvest from October
EOF
echo "buy a new hose" > 'garden/to do.txt'
for i in $(seq 1 7300); do echo "2026,$i,$((i * 7 % 90)) litres"; done > garden/water.csv
touch -d "2026-03-14 10:12" garden/seeds.txt
touch -d "2026-12-20 17:45" 'garden/to do.txt'
touch -d "2026-10-31 08:30" garden/water.csv
touch -d "2026-08-02 19:03" garden/photos
