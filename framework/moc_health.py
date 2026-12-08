"""MOC structure check: how KB-STRUCT-002 is verified.

Prints four numbers that point at where to read. They are leads, not verdicts:
whether a relation sentence is any good still takes a person reading it.

1. Isolated notes within a map: a note that a MOC collects but that has no body
   link, in either direction, to any other note the same MOC collects.
2. Notes unreachable from any MOC: notes in a `Note/` folder that a breadth-first
   walk along body wikilinks, starting from every MOC and the home note, never
   reaches. "Not collected directly" (one hop) is printed beside it; the
   difference is notes collected through a hub note at the second hop or later,
   which is by design and not a defect.
3. Maps that share notes but do not link each other: two MOCs collect the same
   notes, yet neither body links to the other. The shared notes are where the
   two maps meet.
4. MOCs that collect notes but link to no other MOC. A map that collects no
   note yet - a fresh domain template, a map of conventions - is left out.

Method: wikilinks resolve by file name and by frontmatter `aliases`; frontmatter
(including `up:`), fenced code and `![[...]]` embeds are not counted. A MOC is a
file whose name ends in `_MOC.md` or that sits in a `Map/` folder. The home note
is a starting point for reachability but is left out of items 3 and 4.

Usage:
    python tools/moc_health.py
    python tools/moc_health.py --home Home.md --list-unreachable
"""
import argparse
import collections
import os
import re
import sys

SKIP_DIRS = {".git", ".obsidian", ".trash", "node_modules"}
DEFAULT_HOME = "Home.md"
LINK_RE = re.compile(r"(?<!!)\[\[([^\]\|#\^]+)(?:[#\^][^\]\|]*)?(?:\|[^\]]*)?\]\]")
FM_RE = re.compile(r"^---\n(.*?)\n---", re.S)
FENCE_RE = re.compile(r"```.*?```", re.S)
ALIASES_RE = re.compile(r"^aliases:\s*\n((?:[ \t]+-.*\n?)+)", re.M)
ALIAS_ITEM_RE = re.compile(r"-\s*[\"']?([^\"'\n]+?)[\"']?\s*$", re.M)


def load_vault(root):
    files = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith(".md"):
                path = os.path.join(dp, fn)
                rel = os.path.relpath(path, root).replace("\\", "/")
                with open(path, encoding="utf-8-sig", errors="replace") as fh:
                    files[rel] = fh.read()
    return files


def build_resolver(files):
    name2rel = {}
    for rel in files:
        name2rel.setdefault(os.path.basename(rel)[:-3], rel)
    for rel, text in files.items():
        fm = FM_RE.match(text)
        if not fm:
            continue
        block = ALIASES_RE.search(fm.group(1) + "\n")
        if block:
            for alias in ALIAS_ITEM_RE.findall(block.group(1)):
                name2rel.setdefault(alias.strip(), rel)

    def resolve(target):
        target = target.strip()
        return name2rel.get(target) or name2rel.get(target.split("/")[-1])

    return resolve


def body_links(text, resolve, self_rel):
    fm = FM_RE.match(text)
    body = text[fm.end():] if fm else text
    body = FENCE_RE.sub("", body)
    out = set()
    for target in LINK_RE.findall(body):
        rel = resolve(target)
        if rel and rel != self_rel:
            out.add(rel)
    return out


def is_moc(rel, home):
    return rel.endswith("_MOC.md") or "/Map/" in "/" + rel or rel == home


def is_note(rel):
    return "/Note/" in "/" + rel


def label(rel):
    return os.path.basename(rel)[:-3]


def analyze(files, home=DEFAULT_HOME):
    """Return the four results as plain data, so tests and the printer share one source."""
    resolve = build_resolver(files)
    links = {rel: body_links(text, resolve, rel) for rel, text in files.items()}
    mocs = sorted(r for r in files if is_moc(r, home))
    maps = [m for m in mocs if m != home]
    notes = sorted(r for r in files if is_note(r))
    collected = {m: {t for t in links[m] if is_note(t)} for m in mocs}

    isolated = []
    for m in maps:
        members = collected[m]
        if not members:
            continue
        alone = sorted(
            n for n in members
            if not (links[n] & members) and not any(n in links[o] for o in members if o != n)
        )
        isolated.append((label(m), len(members), alone))

    direct = set().union(*collected.values()) if collected else set()
    seen = set(mocs)
    frontier = list(mocs)
    while frontier:
        nxt = []
        for rel in frontier:
            for t in links[rel]:
                if t not in seen:
                    seen.add(t)
                    nxt.append(t)
        frontier = nxt
    unreachable = [n for n in notes if n not in seen]

    unlinked_pairs = []
    for i, a in enumerate(maps):
        for b in maps[i + 1:]:
            shared = len(collected[a] & collected[b])
            if shared and b not in links[a] and a not in links[b]:
                unlinked_pairs.append((shared, label(a), label(b)))

    no_outlinks = [label(m) for m in maps
                   if collected[m] and not any(is_moc(t, home) for t in links[m])]

    return {
        "isolated": isolated,
        "notes": len(notes),
        "not_collected": sum(1 for n in notes if n not in direct),
        "unreachable": unreachable,
        "unlinked_pairs": sorted(unlinked_pairs, reverse=True),
        "no_outlinks": no_outlinks,
    }


def main(argv=None):
    root_default = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
    parser = argparse.ArgumentParser(description="MOC structure check (KB-STRUCT-002)")
    parser.add_argument("--root", default=root_default, help="vault root (default: the folder above this script)")
    parser.add_argument("--home", default=DEFAULT_HOME, help="vault-relative path of the home note (default: Home.md)")
    parser.add_argument("--list-unreachable", action="store_true", help="list the paths of unreachable notes")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    r = analyze(load_vault(args.root), args.home)

    print("== 1. Isolated notes within a map (collected / isolated) ==")
    for name, total, alone in sorted(r["isolated"], key=lambda x: (-len(x[2]), -x[1], x[0])):
        print(f"{name}\t{total}\t{len(alone)}")

    print("\n== 2. Notes unreachable from any MOC ==")
    print(f"Note/ notes {r['notes']}; not collected directly {r['not_collected']}; "
          f"unreachable {len(r['unreachable'])}")
    by_domain = collections.Counter(n.split("/")[0] for n in r["unreachable"])
    if by_domain:
        print("unreachable by top folder: " + ", ".join(f"{d} {c}" for d, c in by_domain.most_common()))
    if args.list_unreachable:
        for n in r["unreachable"]:
            print("  " + n)

    print("\n== 3. Maps that share notes but do not link each other (most shared first) ==")
    for shared, a, b in r["unlinked_pairs"]:
        print(f"{shared}\t{a} <-> {b}")

    print("\n== 4. MOCs that collect notes but link to no other MOC ==")
    for name in r["no_outlinks"]:
        print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
