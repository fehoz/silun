# Where did my disk go? silun

`dusage.py` shows which folders are using the most disk space, as a sorted tree with percentages and bars in your terminal. Run it as `python3 dusage.py PATH`, or with no path for the current folder; it needs Python 3.10 or newer and nothing else, and it only reads.

Here it is on a small test tree, two levels deep:

```
$ python3 dusage.py demo -d 2
```

```text
11.0 MiB in 4 files under demo
   8.0 MiB  72.7% ###############      photos/
   6.0 MiB  54.5% ###########            raw/
   3.0 MiB  27.3% #####                music/
   4.0 KiB   0.0%                      notes/
```

Every option is listed by:

```
python3 dusage.py --help
```


Read each row as size, share of the whole starting folder, a bar where twenty marks mean everything, then the folder name, indented under its parent. So `raw/` is inside `photos/`, and its 6 MiB are already part of the 8 MiB above it; do not add the two together. The files sitting directly in a folder count toward that folder's size but get no row of their own.

By default you see one level and at most ten folders at each level. Raise those with `-d` (`--depth`) and `-n` (`--top`). To cut the noise, `--min-size 100M` hides anything smaller (`K`, `M` and `G` suffixes are in powers of 1024). Whenever rows are left out, a line says how many, so a short list never pretends to be the whole story.

`--exclude` takes a glob that is matched against file and folder names, not full paths, and can be repeated: `--exclude .git --exclude '*.iso'`. Excluded items are not counted at all. `-x`, or `--one-filesystem`, stops the scan from crossing into other mounted drives, which is what you usually want when starting at `/`.

For further processing, `--json` prints nested objects with `name`, `bytes` and `files`, as deep as `--depth` says; the `--top` and `--min-size` trimming applies only to the text view.

A practical way to hunt down space is to start high and narrow: run it on your home folder with the defaults, pick the biggest row, then run it again on just that folder with `-d 2`. Each run scans from scratch, so starting deeper also finishes sooner. Nothing is ever deleted or moved by the tool; deciding what goes is up to you.

On how the numbers are measured: the tool counts the blocks a file actually occupies, which is why a two-byte note shows up as 4.0 KiB in the example. Pass `--apparent` to add up file lengths instead. A file with several hard links is counted once, so which folder gets the credit depends on the order of the scan. Symbolic links are not followed. The space taken by directory entries themselves is not included, and copy-on-write clones or compression can make the real usage lower than shown, so expect small differences from `du` and larger ones from your operating system's storage panel.

If something cannot be read, usually for lack of permission, the scan carries on, prints up to five warnings plus a count on standard error, and exits with status 1 so you know the totals are low. A path that is not a folder exits 2. Very large trees take a while, since every entry has to be examined and nothing is cached between runs.
