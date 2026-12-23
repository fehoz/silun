#!/usr/bin/env python3
"""silun: show which folders use the most disk space."""
import argparse
import json
import os
import sys
from fnmatch import fnmatch


class Node:
    def __init__(self, name):
        self.name, self.size, self.files, self.children = name, 0, 0, []


def scan(path, name, args, seen, errors, device):
    node = Node(name)
    try:
        entries = list(os.scandir(path))
    except OSError as exc:
        errors.append(f"{path}: {exc.strerror}")
        return node
    for entry in entries:
        if any(fnmatch(entry.name, pat) for pat in args.exclude):
            continue
        try:
            info = entry.stat(follow_symlinks=False)
            is_dir = entry.is_dir(follow_symlinks=False)
        except OSError as exc:
            errors.append(f"{entry.path}: {exc.strerror}")
            continue
        if is_dir:
            if args.one_filesystem and info.st_dev != device:
                continue
            child = scan(entry.path, entry.name, args, seen, errors, device)
            node.children.append(child)
            node.size += child.size
            node.files += child.files
            continue
        if info.st_nlink > 1:
            key = (info.st_dev, info.st_ino)
            if key in seen:
                continue  # count each hard-linked file once
            seen.add(key)
        blocks = getattr(info, "st_blocks", None)
        node.size += info.st_size if args.apparent or blocks is None else blocks * 512
        node.files += 1
    return node


def human(n):
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024:
            break
        n /= 1024
    else:
        unit = "TiB"
    return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"


def render(node, total, args, level=0):
    kids = sorted(node.children, key=lambda c: (-c.size, c.name))
    shown = [c for c in kids if c.size >= args.min_size][:args.top]
    for child in shown:
        share = child.size / total if total else 0
        bar = "#" * round(share * 20)
        label = "  " * level + child.name + "/"
        print(f"{human(child.size):>10} {share:>6.1%} {bar:<20} {label}")
        if level + 1 < args.depth:
            render(child, total, args, level + 1)
    hidden = len(kids) - len(shown)
    if hidden:
        print(f"{'':>39}{'  ' * level}({hidden} more not shown)")


def as_dict(node, depth):
    out = {"name": node.name, "bytes": node.size, "files": node.files}
    if depth > 0:
        out["children"] = [as_dict(c, depth - 1) for c in sorted(node.children, key=lambda c: -c.size)]
    return out


def size_arg(text):
    units = {"K": 1024, "M": 1024**2, "G": 1024**3}
    try:
        mult = units.get(text[-1:].upper(), 1)
        return int(float(text[:-1] if mult > 1 else text) * mult)
    except (ValueError, OverflowError):
        raise argparse.ArgumentTypeError(f"bad size {text!r}; try 500K or 10M") from None


def main():
    ap = argparse.ArgumentParser(prog="dusage.py", description="See which folders use disk space.")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("-d", "--depth", type=int, default=1)
    ap.add_argument("-n", "--top", type=int, default=10)
    ap.add_argument("--min-size", type=size_arg, default=0)
    ap.add_argument("-x", "--one-filesystem", action="store_true")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB")
    ap.add_argument("--apparent", action="store_true", help="count file lengths, not allocated blocks")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.depth < 1 or args.top < 1:
        ap.error("--depth and --top must be at least 1")
    if not os.path.isdir(args.path):
        ap.error(f"{args.path} is not a folder")
    errors = []
    root = scan(args.path, args.path, args, set(), errors, os.stat(args.path).st_dev)
    if args.json:
        print(json.dumps(as_dict(root, args.depth), indent=2))
    else:
        print(f"{human(root.size)} in {root.files} files under {args.path}")
        render(root, root.size, args)
    for line in errors[:5]:
        print(f"warning: {line}", file=sys.stderr)
    if errors:
        print(f"warning: {len(errors)} item(s) could not be read; totals are low", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
