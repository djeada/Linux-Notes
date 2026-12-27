## Environment Modules

Ada and Ben work on the same server. Ada's robot arm needs version 1.0 of a program called `rover`, and Ben has started with version 2.0. The package manager installs one version of a program. So the administrator has compiled both and put each into a directory of its own:

```console
$ ls /opt/rover /opt/rover/1.0
/opt/rover:
1.0
2.0

/opt/rover/1.0:
bin
lib
$ rover
bash: rover: command not found
$ /opt/rover/1.0/bin/rover
/opt/rover/1.0/bin/rover: error while loading shared libraries: libplanner.so: cannot open shared object file: No such file or directory
```

Nobody gets in the way of anybody, and nothing works. The shell does not know the directories, and the program does not find its library. The two of them could set `PATH` and `LD_LIBRARY_PATH` by hand. They would have to undo it before they try the other version, without a mistake, for every program on the server. On a computing cluster with hundreds of programs in several versions that is hopeless.

*Environment Modules* does this bookkeeping. For each version, somebody writes down once what has to change. From then on `module load rover/1.0` makes the changes, and `module unload rover/1.0` takes them back.

### A first module

The description is called a *modulefile*. It has the name of the version and lies in a directory with the name of the program:

```console
$ sudo mkdir -p /opt/modulefiles/rover
$ cat <<'END' | sudo tee /opt/modulefiles/rover/1.0 > /dev/null
> #%Module
> module-whatis "Path planner for the rover, version 1.0"
> 
> set root /opt/rover/1.0
> prepend-path PATH            $root/bin
> prepend-path LD_LIBRARY_PATH $root/lib
> setenv       ROVER_HOME      $root
> END
```

The first line tells `module` that this is a modulefile. Without it the file is refused. The language is Tcl, but you can go far without knowing it. `set` defines a variable for use in this file, so that the path is written only once. `prepend-path` puts a directory in front of a list, `append-path` at its end, and `setenv` sets a whole variable.

Then `module` has to know where to look. `MODULEPATH` is for modulefiles what `PATH` is for programs, and `module use` adds a directory to it:

```console
$ module use /opt/modulefiles
$ module avail rover
------------------------------- /opt/modulefiles -------------------------------
rover/1.0
$ module load rover/1.0
$ rover
rover 1.0 with planner 1.0
$ module list
Currently Loaded Modulefiles:
 1) rover/1.0
$ module unload rover/1.0
$ rover
bash: rover: command not found
```

`module avail` shows what there is and `module list` what is loaded. Nothing was installed or removed here. A module only makes a program reachable that already lies on the disk.

### How can a command change my shell?

It should not be possible. A program gets a copy of the environment and cannot reach back into the shell that started it (see [Environment Variables](https://github.com/djeada/Linux-Notes/blob/main/notes/environment_variable.md)). And indeed `module` is no program:

```console
$ type module | head -1
module is a function
$ modulecmd bash load rover/1.0
LD_LIBRARY_PATH=/opt/rover/1.0/lib; export LD_LIBRARY_PATH;
__MODULES_LMALTNAME=rover/1.0\&as\|rover/default\&as\|rover/latest; export __MODULES_LMALTNAME;
PATH=/opt/rover/1.0/bin:/usr/local/bin:/usr/bin:/bin; export PATH;
_LMFILES_=/opt/modulefiles/rover/1.0; export _LMFILES_;
LOADEDMODULES=rover/1.0; export LOADEDMODULES;
ROVER_HOME=/opt/rover/1.0; export ROVER_HOME;
test 0;
```

`modulecmd` is the program. It reads the modulefile, works out the new values, and *prints* them as lines for the shell. `module` is a function that lets the shell execute what was printed, with `eval`.

![The function module starts modulecmd, which reads the modulefile and prints assignments that the shell then executes](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/modules_eval.svg)

This has two useful consequences. When a module does something strange, you can look at the lines it produces, as we just did. `module show rover/1.0` gives the same information in a more readable form. And the trick works in every shell: replace `bash` by `fish`, `zsh` or `tcsh`, and `modulecmd` prints the language of that shell.

It also explains the most common error. If the function has never been defined, there is no `module`. The package puts the definition into `/etc/profile.d/modules.sh`, which only login shells read. After the installation you therefore have to log in again. In a script that starts from nothing, as cron does, it is missing too:

```console
$ cat > job.sh <<'END'
> #!/bin/bash
> module load rover/1.0
> rover
> END
$ chmod +x job.sh
$ env -i ./job.sh
./job.sh: line 2: module: command not found
./job.sh: line 3: rover: command not found
```

There are two ways out. Write `. /etc/profile.d/modules.sh` into the script before the first `module`, or make the script a login shell with `#!/bin/bash -l`. We will come back to this script. The startup files are explained in [Shells and Bash Configuration](https://github.com/djeada/Linux-Notes/blob/main/notes/shells_and_bash_configuration.md).

### Two versions, and why they must exclude each other

The second version gets its modulefile, and Ben loads it while the first is still there:

```console
$ sed 's/1\.0/2.0/' /opt/modulefiles/rover/1.0 | sudo tee /opt/modulefiles/rover/2.0 > /dev/null
$ module load rover/1.0
$ module load rover/2.0
$ rover
rover 2.0 with planner 2.0
$ module unload rover/2.0
$ rover
rover 1.0 with planner 1.0
$ echo "[$ROVER_HOME]"
[]
```

It looks fine, because version 2.0 was put in front of 1.0, and unloading removed it from the list again. But `ROVER_HOME` is empty. Such a variable has only one value. Version 2.0 replaced it, and on leaving it deleted it, although 1.0 is still loaded and needs it. So say in the modulefile that no two versions may be loaded together. `conflict` belongs at the top, before anything is changed:

```console
$ module unload rover/1.0
$ sudo sed -i '2i conflict rover' /opt/modulefiles/rover/1.0 /opt/modulefiles/rover/2.0
$ module load rover/1.0
$ module load rover/2.0
Loading rover/2.0
  ERROR: Module cannot be loaded due to a conflict.
    HINT: Might try "module unload rover/1.0" first.
$ module switch rover/2.0
$ rover
rover 2.0 with planner 2.0
$ echo "$ROVER_HOME"
/opt/rover/2.0
$ module unload rover
```

`switch` unloads the old version and loads the new one in one step. (`swap` is another name for it.)

What do you get with `module load rover`, without a version? The highest one, unless the administrator has chosen another. A file named `.version` in the directory does that, or a symbolic link `default`:

```console
$ printf '#%%Module\nset ModulesVersion 1.0\n' | sudo tee /opt/modulefiles/rover/.version > /dev/null
$ module avail rover
------------------------------- /opt/modulefiles -------------------------------
rover/1.0(default)  rover/2.0

Key:
(symbolic-version)
$ module load rover
$ rover
rover 1.0 with planner 1.0
$ module purge
```

For trying things out the default is comfortable. In anything you want to repeat next year, write the version. Defaults change when new software is installed, and your results would change with them.

### Modules that need others

A program often needs another one: a library built with a certain compiler, for example. `prereq` states this. Suppose there are maps that only version 2.0 can read:

```console
$ cat <<'END' | sudo tee /opt/modulefiles/maps > /dev/null
> #%Module
> prereq rover/2.0
> setenv ROVER_MAPS /opt/maps
> END
$ module load maps
Loading maps
  Loading requirement: rover/2.0
$ module list
Currently Loaded Modulefiles:
 1) rover/2.0 <aL>   2) maps

Key:
<module-tag>  <aL>=auto-loaded
$ module unload maps
Unloading maps
  Unloading useless requirement: rover/2.0
```

`rover/2.0` was loaded because it was needed, which the mark `aL` for auto-loaded says, and it was unloaded when nobody needed it any more. Modules has done this by default since version 5. Older versions, which you still find on clusters, stop with an error and tell you what to load first. If the wrong version is there already, both refuse:

```console
$ module load rover/1.0
$ module load maps
Loading rover/2.0
  ERROR: Module cannot be loaded due to a conflict.
    HINT: Might try "module unload rover/1.0" first.

Loading maps
  ERROR: Load of requirement rover/2.0 failed
$ module purge
```

`module purge` unloads everything. It is the way back to a known state if you no longer know what you have loaded. On some clusters it also removes modules that the administrators load for everybody, so look at `module list` first. (They can mark these as *sticky*, and then `purge` leaves them.)

You will meet modulefiles that test `is-loaded` in an `if` and print an error themselves. This works, but `prereq` is shorter, and `module` can act on it.

A set of modules that belongs together can be saved under a name:

```console
$ module load rover/2.0 maps
$ module save survey
$ module purge
$ module restore survey
Loading rover/2.0
Loading maps
$ module list
Currently Loaded Modulefiles:
 1) rover/2.0   2) maps
$ module purge
```

The collection is a file in `~/.module`, and `module savelist` lists them. It contains the full versions that were loaded.

### In scripts and on clusters

For the present session `module use` was enough. For everybody, the directory goes into a file of the package. Then our script works, as soon as it is a login shell:

```console
$ echo /opt/modulefiles | sudo tee -a /etc/environment-modules/modulespath
/opt/modulefiles
$ sed -i -e '1s/$/ -l/' -e '2i module purge' job.sh
$ cat job.sh
#!/bin/bash -l
module purge
module load rover/1.0
rover
$ env -i ./job.sh
rover 1.0 with planner 1.0
```

This is also the pattern for the job scripts of a cluster. Start with `module purge`, then load each module with its version. Without `purge` the job may inherit whatever was loaded in the terminal from which you sent it, and it will behave differently for your colleague. Do not load modules in `~/.bashrc` for the same reason. Your scripts would work only for you, and every new shell would take longer.

How much longer? Each call of `module` starts a Tcl program, which took about 20 ms in our machine. That is the same with ten modulefiles and with five thousand, because `load` opens only the file it needs. `module avail` opens all of them, to see whether they are modulefiles at all:

![Files opened by module avail and module load against the number of modulefiles, with and without a cache](https://github.com/djeada/Linux-Notes/raw/refs/heads/main/notes/resources/plots/modules_opened.svg)

On a local disk that hardly matters. With 5000 modulefiles `module avail` took about 0.6 seconds. On a cluster the files usually lie on a network drive, where each opening is a question to a distant server. There the administrator can run `module cachebuild` (since version 5.3), which puts all modulefiles of a directory into a single file. Do not forget to run it again after every change.

### When it does not do what you expect

If the wrong version runs, ask the shell which file it takes, with `type -a rover`, and compare with `module list`. Usually something else has put a directory in front of `PATH` after the module was loaded: a line in `~/.bashrc`, or an activated virtual environment of Python.

If the module loads and the program is still not found, the path in the modulefile is wrong. `module load` does not check whether the directories exist. `module show` prints them, so test them with `ls`.

If a module is not found, look at `echo "$MODULEPATH"`. Each distribution begins with its own directories. On RHEL and Fedora `/etc/modulefiles` and `/usr/share/modulefiles` are searched, on Debian `/etc/environment-modules/modules`.

One trap is in many examples on the web, which set `MANPATH` for the manual pages:

```console
$ cat <<'END' | sudo tee /opt/modulefiles/trap > /dev/null
> #%Module
> prepend-path MANPATH /opt/rover/1.0/share/man
> END
$ man -w ls
/usr/share/man/man1/ls.1.gz
$ module load trap
$ man -w ls
No manual entry for ls
$ module unload trap
```

As soon as `MANPATH` has a value, `man` looks only there, and the manual pages of the system are gone. You rarely need the line. For every directory `.../bin` in `PATH`, `man` looks into the neighbouring `.../share/man` by itself. If the pages are somewhere else, begin the value with a colon, `prepend-path MANPATH :/some/where`, which stands for the usual places. (Since version 5.7 `module` takes care of this itself. Debian 13 has 5.5.)

### Installing it, and the alternatives

The package is called `environment-modules` on Debian, Ubuntu, Fedora and RHEL, and `Modules` on openSUSE. RHEL and Fedora use it themselves. After `dnf install openmpi` there is no `mpirun` until you say `module load mpi/openmpi-x86_64`, because several MPI libraries can be installed side by side.

On many clusters the command `module` comes from another program, *Lmod*. It understands the same commands and modulefiles, and in addition modulefiles in Lua. It also hides modules that do not fit to the loaded compiler. `module --version` tells you which one you have. Nobody writes hundreds of modulefiles by hand. Tools such as Spack and EasyBuild compile the software and write the modulefiles for it.

A module changes variables, and that is all. It does not separate anything. Two programs that want different versions of the same library can still disturb each other through `LD_LIBRARY_PATH` (see [Running Executables](https://github.com/djeada/Linux-Notes/blob/main/notes/running_executables.md)). For Python packages use a virtual environment, perhaps on top of a Python from a module. If you want to take the complete environment to another computer, use a [container](https://github.com/djeada/Linux-Notes/blob/main/notes/containers_and_docker.md). Modules are the best tool for the case they were made for: many people on one system, with many versions that are installed once.

### Exercises

**1.** Install the package in a virtual machine and write a modulefile for a small script of your own, in `~/modulefiles/hello/1.0`. Load it, run the script, and unload it. Compare `env | sort` before and after.

<details>
<summary>Answer</summary>

`module use ~/modulefiles` makes the directory known, and the modulefile needs only `#%Module` and a line `prepend-path PATH ...` with the directory of the script. After loading, `PATH` is longer, and there are some new variables: `LOADEDMODULES` and `_LMFILES_`. This is the memory of `module`. A program that runs and ends cannot remember anything, so the list of loaded modules is kept in the environment too.

</details>

**2.** Two modules both contain `prepend-path PATH /opt/common/bin`. You load both and unload one. Is `/opt/common/bin` still in `PATH`, and should it be?

<details>
<summary>Answer</summary>

It should be, because the other module still needs it, and it is. `module` counts how often a directory was added, in variables such as `__MODULES_SHARE_PATH`, and removes it when the count is down to zero. With a hand-written pair of scripts for loading and unloading you would have broken the second program.

</details>

**3.** A colleague suggests a script `load_rover.sh` that contains `module load rover/2.0`, to be started with `./load_rover.sh`. Why does it not help, and what would?

<details>
<summary>Answer</summary>

The script is a process of its own. The module is loaded in that process and disappears with it. `source load_rover.sh` works, because then your shell reads the line. So does a saved collection, or a function in `~/.bashrc`.

</details>

**4.** `module load rover/2.0` prints no error, but `rover` still says that it is version 1.0. How do you find the reason?

<details>
<summary>Answer</summary>

`type -a rover` shows all candidates in their order. If it says that `rover` is an alias or a function, that wins over every directory. If another directory is in front of `/opt/rover/2.0/bin`, something changed `PATH` after the module was loaded. If the right file is first and prints the wrong version, look at the libraries with `ldd "$(command -v rover)"` and at the paths in `module show rover/2.0`.

</details>

**5.** Why does `sudo rover` fail after `module load rover/1.0`, and how can root run the program?

<details>
<summary>Answer</summary>

`sudo` gives the command a `PATH` of its own and drops `LD_LIBRARY_PATH`, so everything the module did is lost. `sudo bash -lc 'module load rover/1.0; rover'` loads the module in the shell of root. Ask first whether root has to run it at all.

</details>
