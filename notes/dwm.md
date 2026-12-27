## Dynamic Window Manager (dwm)

You have a terminal open and start a second one. It covers the first. You move it aside, make it smaller, open an editor, and move all three again. In an hour you have reached for the mouse a hundred times, and nothing of it was work.

A *tiling* window manager takes this over. It divides the whole screen among the windows, without gaps and without overlaps, and with every new window it divides anew. You do not say where a window should be, only which one is the most important. dwm, the *dynamic window manager*, does this with one simple rule and about two thousand lines of C. It has no settings menu and no configuration file. Whoever wants it different changes the program itself, and that is easier than it sounds.

![A screen with three terminals: a large one on the left, two smaller ones above each other on the right, and a thin bar at the top](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/dwm_tiled.png)

### What a window manager is

On Linux the desktop is not one program. With the *X Window System* (X11), a server controls the screen, the keyboard and the mouse. Programs ask it for a rectangle and draw in it. Where this rectangle lies, whether it has a frame, and what happens when you press a certain key, is decided by yet another program, and this is the window manager. It can be exchanged like any other program, even while the others are running.

This makes it easy to try one. You need not log out:

```bash
sudo apt install dwm suckless-tools stterm xserver-xephyr
Xephyr :1 -screen 1280x720 &
DISPLAY=:1 dwm &
```

Xephyr is an X server whose screen is a window on your desktop. (These lines were not run for this note, because they need a desktop. We used `Xvfb` instead, a server whose screen exists only in memory. All pictures and numbers here come from it.) The package `suckless-tools` contains `dmenu`, which starts programs, and `slock`, which locks the screen. They come from the same people as dwm, [suckless.org](https://suckless.org/). `stterm` is their terminal.

If you like it, choose "dwm" at the login screen, usually behind a small wheel next to the password. The package has registered itself there. Without a login screen, write `exec dwm` into `~/.xinitrc` and start with `startx`.

### Three windows

Nearly all keys go together with one other key, the *modifier*, and this is Alt. The first one to learn is Alt+Shift+Enter. It opens a terminal. We start dwm, press it three times, and look each time where the windows are. (`press` and `windows` are two helpers from [the setup of this note](https://github.com/djeada/Linux-Notes/blob/main/examples/dwm.sh). The first presses keys, the second prints x, y and the size of each window.)

```console
$ dwm &
$ sleep 1
$ press alt+shift+Return
$ windows
   0   19  1276 x 693
$ press alt+shift+Return
$ windows
   0   19   700 x 693
 704   19   574 x 693
$ press alt+shift+Return
$ windows
   0   19   700 x 693
 704   19   574 x 342
 704  363   574 x 355
```

The first window gets everything below the bar. The second one takes the *master area* on the left, and the first moves to the *stack* on the right. From the third on, the stack is divided evenly. That is the whole rule:

![Measured positions of the windows: one, two, three and four windows, then two masters, then a wider master area](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/dwm_layouts.svg)

A new window always becomes the master. If that is not what you want, bring another one there. Alt+J and Alt+K move the focus through the windows, and Alt+Enter exchanges the focused one with the master:

```console
$ press alt+j
$ press alt+Return
$ press alt+l alt+l
$ windows
   0   19   826 x 693
 832   19   442 x 342
 832  363   442 x 355
$ press alt+h alt+h
```

Alt+L makes the master area wider and Alt+H narrower, in steps of 5 % of the screen. Alt+I puts one more window into the master area, and Alt+D one less.

You close a window with Alt+Shift+C, or with `exit` in the terminal. There is no button for it.

### One window alone, or all in disorder

For reading a long text you want one window only. Alt+M switches to the layout *monocle*, in which every window has the full size and Alt+J turns the pages. Alt+T brings the tiles back:

```console
$ press alt+m
$ windows
   0   19  1276 x 693
   0   19  1276 x 693
   0   19  1276 x 693
$ press alt+t
```

The third layout, with Alt+F, is the one you know from other desktops: the windows float. Hold Alt and drag with the left mouse button to move a window, with the right one to resize it. Alt+Space jumps between the last two layouts.

Often a single window should float and the rest stay tiled, a calculator for example. Alt+Shift+Space does this for the focused window. Dialogs float by themselves.

In the bar at the top you see the layout as a small sign, `[]=` for tiles, `[M]` for monocle (or the number of windows) and `><>` for floating.

### Tags

Sooner or later the screen is too small. Other desktops have several workspaces, and a window lives in one of them. dwm has nine *tags*, and this is a little different. A tag is a label on a window. A window can have more than one, and you choose which labels you want to see, also several at a time.

```console
$ windows | wc -l
3
$ press alt+shift+2
$ windows | wc -l
2
$ press alt+2
$ windows
   0   19  1276 x 693
$ press alt+0
$ windows | wc -l
3
$ press alt+1
```

Alt+Shift+2 has given the focused window the tag 2, so it left the view of tag 1. Alt+2 shows it, alone and with the whole screen. Alt+0 shows all tags together. With Ctrl in addition, you add instead of replacing: Alt+Ctrl+2 adds tag 2 to the view, and Alt+Ctrl+Shift+2 adds it to the window. So the mail can be on 1, the editor on 2, and a terminal that you need for both on 1 and 2.

Alt+Tab goes back to the view before. That is the key you will use most.

With several monitors, each has its own set of tags. Alt+comma and Alt+period move the focus to another monitor, and with Shift they take the window along.

### All keys on one page

| Key | Effect |
| --- | --- |
| Alt+Shift+Enter | new terminal |
| Alt+P | `dmenu`: type the beginning of a program's name, press Enter |
| Alt+J, Alt+K | next, previous window |
| Alt+Enter | focused window becomes the master |
| Alt+H, Alt+L | master area narrower, wider |
| Alt+I, Alt+D | one more, one fewer window in the master area |
| Alt+T, Alt+M, Alt+F | tiles, monocle, floating |
| Alt+Space, Alt+Shift+Space | last layout; let this window float |
| Alt+1 to Alt+9, Alt+0 | show a tag, show all |
| Alt+Shift+1 to 9 | give the window this tag |
| Alt+Tab | the view before |
| Alt+B | bar on, off |
| Alt+Shift+C | close the window |
| Alt+Shift+Q | leave dwm |

This is the default of the original. If a key does nothing, look into `man dwm`, because a distribution may have changed it. Debian brings four versions, one of them with the Windows key in the place of Alt. `sudo update-alternatives --config dwm` lets you choose.

### The bar

The right side of the bar shows whatever stands in the name of the root window, the background behind all windows. dwm does not care what it is. So every program can write there:

```console
$ xsetroot -name "$(date '+%a %d %b, %H:%M')"
$ xprop -root WM_NAME
WM_NAME(STRING) = "Mon 28 Dec, 09:00"
```

A loop in the background makes a clock of it. This belongs into `~/.xinitrc` or `~/.xsession`, before `exec dwm`:

```bash
while true; do
    xsetroot -name "$(cut -d' ' -f1 /proc/loadavg) | $(date '+%a %d %b, %H:%M')"
    sleep 20
done &
```

A script that starts twenty programs every second needs more power than dwm itself. Every 20 seconds is enough for a clock without seconds.

### Making it your own

All settings are in a C file. This sounds like a joke at first, but consider what it saves: no parser for a configuration language, no documentation for it, no error messages. The compiler checks your settings, and the result is a program that can do exactly what you need. Get the source and build it once:

```console
$ git clone -q https://git.suckless.org/dwm
$ cd dwm
$ git -c advice.detachedHead=false checkout -q 6.8
$ wc -l dwm.c config.def.h
 2165 dwm.c
  117 config.def.h
 2282 total
$ make > /dev/null
```

(To build it you need the packages `libx11-dev`, `libxft-dev` and `libxinerama-dev`.) `make` has copied `config.def.h` to `config.h`. The second one is yours. Do not change the first, because the next version will bring a new one, and then you want to see what is different. In `config.h` you find the border, the colours, the keys and the rules:

```console
$ grep -n -E 'borderpx|col_cyan|define MODKEY|termcmd\[|XK_p,' config.h
4:static const unsigned int borderpx  = 1;        /* border pixel of windows */
14:static const char col_cyan[]        = "#005577";
18:     [SchemeSel]  = { col_gray4, col_cyan,  col_cyan  },
49:#define MODKEY Mod1Mask
61:static const char *dmenucmd[] = { "dmenu_run", "-m", dmenumon, "-fn", dmenufont, "-nb", col_gray1, "-nf", col_gray3, "-sb", col_cyan, "-sf", col_gray4, NULL };
62:static const char *termcmd[]  = { "st", NULL };
66:     { MODKEY,                       XK_p,      spawn,          {.v = dmenucmd } },
```

We want a wider border in orange for the focused window, the Windows key instead of Alt (Alt is used by many programs, in the terminal for example), and Shift+Win+S for a picture of the screen:

```console
$ sed -i 's/borderpx  = 1/borderpx  = 4/; s/"#005577"/"#d95f0e"/; s/define MODKEY Mod1Mask/define MODKEY Mod4Mask/' config.h
$ sed -i '/XK_p, /a\	{ MODKEY|ShiftMask, XK_s, spawn, SHCMD("scrot") },' config.h
$ make > /dev/null
$ diff config.def.h config.h
4c4
< static const unsigned int borderpx  = 1;        /* border pixel of windows */
---
> static const unsigned int borderpx  = 4;        /* border pixel of windows */
14c14
< static const char col_cyan[]        = "#005577";
---
> static const char col_cyan[]        = "#d95f0e";
49c49
< #define MODKEY Mod1Mask
---
> #define MODKEY Mod4Mask
66a67
>       { MODKEY|ShiftMask, XK_s, spawn, SHCMD("scrot") },
```

`Mod1` is Alt and `Mod4` the Windows key. `sudo make install` would put it into `/usr/local/bin`, where it is found before the one of the package.

Now the running dwm has to be replaced. The windows do not belong to it, so they survive if you do it right. The trick is a loop in `~/.xinitrc`, instead of `exec dwm`:

```bash
while true; do
    dwm || break
done
```

Now Alt+Shift+Q starts the new version, and all windows are still there. (To log out for real, end the loop: `pkill xinit`, or a key of your own.) Let us see whether the windows also remember their tags:

```console
$ press alt+shift+q
$ ~/dwm/dwm &
$ sleep 1
$ windows
   0   19   694 x 693
 704   19   568 x 342
 704  369   568 x 342
$ press super+2
$ windows
$ press super+1
```

All three terminals are there, and nothing in them was interrupted. But one of them had the tag 2, and now tag 2 is empty. The tags live in the memory of dwm and are gone with it, so every window has got the tag that was in view. The same screen with our own dwm:

![The same three terminals with an orange border and the time in the bar](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/dwm_own.png)

Rules are worth a look too. They say what happens with certain programs, for example that the browser always goes to tag 9:

```c
static const Rule rules[] = {
	/* class      instance    title       tags mask     isfloating   monitor */
	{ "Gimp",     NULL,       NULL,       0,            1,           -1 },
	{ "Firefox",  NULL,       NULL,       1 << 8,       0,           -1 },
};
```

`1 << 8` is a one, moved eight places to the left. Each tag is a bit, the first one is `1 << 0`. `xprop WM_CLASS` and a click on a window tell you its class; it is the second of the two words.

For bigger changes there are [patches](https://dwm.suckless.org/patches/), files with differences that others have made: gaps between the windows, a tray for icons, a window that appears at a key and vanishes again (a *scratchpad*). You apply one with `patch -p1 < file.diff` and compile again. The first one nearly always works. The third often fails, because each was made for the original and they change the same lines. Then you have to understand the code and put it in by hand. Keep your version in Git, with one commit for each patch, and you can always go back.

### Is it for you?

A window manager this small is not a desktop. There is no volume control, no menu for the wireless network, no notifications and no icons, and the size of the letters on a sharp laptop screen is your problem too. You put together what you need, and at the end you know every part. Some people love this. Others want to work.

Do not do it for the memory:

```console
$ grep -E '^Pss:' /proc/$(pgrep -x dwm)/smaps_rollup
Pss:                2821 kB
```

That is less than 3 MB. i3 needed 6 MB in the same place and Openbox 10 MB. So dwm wins, but nobody will notice the difference as long as a web browser is running.

There is a more serious question. dwm needs an X server, and X11 is on its way out. Its successor is Wayland, where the window manager and the display server are one program, so a window manager cannot simply be carried over. RHEL 10 [no longer has an X server](https://www.redhat.com/en/blog/rhel-10-plans-wayland-and-xorg-server) of its own, and GNOME 50 removed its X11 session in 2026. X11 will be available in Debian and others for years, but if you are starting now and want to stay with one thing, look at [dwl](https://codeberg.org/dwl/dwl), which rebuilds dwm for Wayland, or at Sway. Sway and its older brother for X11, i3, have an ordinary configuration file and more documentation. They are the better choice for people who want tiles and no C.

### Exercises

**1.** Four windows are open. You press Alt+I once and then Alt+M. What do you see after each? And what after Alt+T?

<details>
<summary>Answer</summary>

After Alt+I there are two windows on the left and two on the right, each a quarter of the screen (the left ones a little wider, 55 %). After Alt+M there is one window with the full size, and the others lie behind it. With Alt+T the two and two are back, because the number of masters is remembered for the tag.

</details>

**2.** A window is gone. It was neither closed nor has the program crashed. How can this have happened, and how do you find it again?

<details>
<summary>Answer</summary>

Probably you have pressed Alt+Shift and a number, and the window now has another tag. The bar shows a small square at each tag that has windows. Alt+0 shows all of them, and there you can focus it and give it the right tag again. The other possibility is monocle, where it is behind another window.

</details>

**3.** Write a line for `config.h` that locks the screen with Win+Shift+L, and say why `system("slock")` would be a bad idea in its place.

<details>
<summary>Answer</summary>

`{ MODKEY|ShiftMask, XK_l, spawn, SHCMD("slock") },` in the list `keys`. `spawn` starts the program in a process of its own, and dwm goes on at once. `system` waits for its end. dwm has only one thread, so it would draw and move nothing until the screen is unlocked. Compile, restart dwm, and try it, with a second way to log in at hand.

</details>

**4.** You get a new version of dwm with `git pull`. Which file do you compare with your `config.h` and what do you do if `make` fails now?

<details>
<summary>Answer</summary>

`diff config.def.h config.h`. If the new version knows a new setting, your old `config.h` does not define it, and the compiler says so: `'refreshrate' undeclared`, for example. Copy the missing lines from `config.def.h`. The compiler is the one who tells you about every change that concerns you.

</details>
