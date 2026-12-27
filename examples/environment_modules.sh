# packages: environment-modules
for v in 1.0 2.0; do
    sudo mkdir -p /opt/rover/$v/bin /opt/rover/$v/lib
    printf 'const char *planner(void) { return "planner %s"; }\n' $v > p.c
    printf '#include <stdio.h>\nconst char *planner(void);\nint main(void) { printf("rover %s with %%s\\n", planner()); }\n' $v > r.c
    sudo gcc -shared -fPIC -Wl,-soname,libplanner.so -o /opt/rover/$v/lib/libplanner.so p.c
    sudo gcc -o /opt/rover/$v/bin/rover r.c -L/opt/rover/$v/lib -lplanner
done
rm p.c r.c
export PATH=/usr/local/bin:/usr/bin:/bin
. /etc/profile.d/modules.sh
