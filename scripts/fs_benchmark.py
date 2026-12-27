#!/usr/bin/env python3
"""Measure a filesystem with a growing number of parallel workers.

    python3 fs_benchmark.py /srv/test                              # one file of 128 MiB per worker
    python3 fs_benchmark.py /srv/test --size 0.004 --files 500     # many small files instead
    python3 fs_benchmark.py /srv/test --plot result.png            # and a plot (needs matplotlib)

Every worker is a process that writes its own files, forces each of them to the disk with
fsync, and reads them back. All workers start together, and the speed is what they wrote
together divided by the time until the last one was ready. Before the files are read, their
pages are dropped from memory, so that the disk is measured and not the page cache.

The column "disk wrote" is what the kernel counted at the block device, compared with what
the program wrote. The difference is journals, metadata and copies, and other programs that
use the same disk. It is missing where there is no such device, for example on NFS, and it
counts only the first disk of a Btrfs that has several.

The files are deleted at the end. Nothing else in the directory is touched.
"""

import argparse
import multiprocessing as mp
import os
import tempfile
import time
from pathlib import Path

MIB = 1024 * 1024
CHUNK = 4 * MIB


def write_file(path, size):
    block = os.urandom(min(size, CHUNK))
    with open(path, "wb", buffering=0) as file:
        file.writelines(block[: size - start] for start in range(0, size, CHUNK))
        os.fsync(file.fileno())


def forget_file(path):
    """Ask the kernel to drop the pages of a file, so that the next read needs the disk."""
    with open(path, "rb") as file:
        os.posix_fadvise(file.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)


def read_file(path, _size):
    with open(path, "rb", buffering=0) as file:
        while file.read(CHUNK):
            pass


def worker(work, paths, size, barrier, results):
    barrier.wait()
    start = time.monotonic()
    for path in paths:
        work(path, size)
    results.put((start, time.monotonic()))


def together(work, folders, files, size):
    """Seconds from the first start to the last end, with one process per folder."""
    barrier, results = mp.Barrier(len(folders)), mp.Queue()
    processes = []
    for folder in folders:
        paths = [folder / str(i) for i in range(files)]
        processes.append(mp.Process(target=worker, args=(work, paths, size, barrier, results)))
        processes[-1].start()
    times = [results.get() for _ in processes]
    for process in processes:
        process.join()
    return max(end for _, end in times) - min(start for start, _ in times)


def disk_of(directory):
    """The statistics file of the block device that a directory is on, or None."""
    here = os.stat(directory).st_dev
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields, source = line.split(" - ")[0].split(), line.split(" - ")[1].split()[1]
        # Btrfs shows files a device number of its own, so compare the mount point instead
        if os.path.exists(fields[4]) and os.stat(fields[4]).st_dev == here and source.startswith("/dev/"):
            device = os.stat(source).st_rdev
            return Path(f"/sys/dev/block/{os.major(device)}:{os.minor(device)}/stat")
    return None


def written(disk):
    """Bytes written to the device so far."""
    os.sync()
    return int(disk.read_text().split()[6]) * 512


def measure(directory, size, files, workers):
    with tempfile.TemporaryDirectory(prefix="fs_benchmark-", dir=directory) as top:
        folders = [Path(top) / f"worker{i}" for i in range(workers)]
        for folder in folders:
            folder.mkdir()
        disk = disk_of(directory)
        before = written(disk) if disk else 0
        write_time = together(write_file, folders, files, size)
        after = written(disk) if disk else 0
        for folder in folders:
            for path in folder.iterdir():
                forget_file(path)
        read_time = together(read_file, folders, files, size)
    total = workers * files * size
    ratio = (after - before) / total if disk else None
    return total / MIB / write_time, total / MIB / read_time, workers * files / write_time, ratio


def plot(rows, path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.plot([r[0] for r in rows], [r[1] for r in rows], marker="o", label="write")
    ax.plot([r[0] for r in rows], [r[2] for r in rows], marker="s", label="read")
    ax.set_xlabel("parallel workers")
    ax.set_ylabel("MiB/s, all workers together")
    ax.set_ylim(bottom=0)
    ax.legend()
    fig.savefig(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path, help="a directory on the filesystem to measure")
    parser.add_argument("--size", type=float, default=128, metavar="MiB", help="size of each file (default 128)")
    parser.add_argument("--files", type=int, default=1, help="files per worker (default 1)")
    parser.add_argument("--workers", type=int, default=os.cpu_count(), help="up to this many (default: all CPUs)")
    parser.add_argument("--plot", type=Path, metavar="FILE", help="save a plot, needs matplotlib")
    args = parser.parse_args()

    size, rows = max(1, round(args.size * MIB)), []
    print("workers  write MiB/s  read MiB/s  files/s  disk wrote")
    for workers in range(1, args.workers + 1):
        write, read, per_second, ratio = measure(args.directory, size, args.files, workers)
        rows.append((workers, write, read))
        wrote = f"{ratio:9.2f}x" if ratio is not None else "         -"
        print(f"{workers:7}  {write:11.1f}  {read:10.1f}  {per_second:7.0f}  {wrote}", flush=True)
    if args.plot:
        plot(rows, args.plot)


if __name__ == "__main__":
    main()
