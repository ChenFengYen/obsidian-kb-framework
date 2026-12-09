"""Generate a radial HTML overview of a domain MOC (KB-VISUAL-006).

On first use pass --curation with a JSON object, possibly empty. On subsequent
runs the page supplies its reviewed relationships, representatives and layout.
See docs/SCRIPTS_REFERENCE.md in the framework repository for the schema.
"""
import argparse
import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys
import tempfile
import urllib.parse

LINK_RE = re.compile(r'(?<!\\)\[\[([^\]|#^]+)')
SEC_RE = re.compile(r'^##\s+(§\d+)\s*(.*)$')
BOLD_RE = re.compile(r'^\*\*([^*]+)\*\*')
BULLET_RE = re.compile(r'^\s*[-*]\s')
INLINE_LABEL_RE = re.compile(r'^\s*[-*]\s+([^\[\]：:]+?)[：:]\s*')
DATA_RE = re.compile(r'<script type="application/json" id="data">(.*?)</script>', re.S)
SUFFIX = '_overview.html'
HERE = os.path.dirname(os.path.abspath(__file__))


class Stop(Exception):
    pass


def index_vault(root):
    files = {}
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith('.')]
        for f in fs:
            if f.endswith('.md'):
                rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/')
                files.setdefault(f[:-3], rel)
    return files


def links_in(text):
    return [t.strip() for t in LINK_RE.findall(text)]


def parse_moc(moc_lines, files, curation):
    """Return section entries, nested groups, note locations and line provenance."""
    unlabeled = curation.get('unlabeled_groups', [])
    sections, groups, notes = [], [], {}
    loc_of_line = {}
    secondary = []
    sec = sub = None
    item = 0

    def is_note(name):
        return name in files and '/Note/' in files[name]

    def new_group(label, parent, rep=None, rep_member=True, basis=None, quote=None):
        gid = f'g{len(groups)}'
        groups.append({'id': gid, 'label': label, 'parent': parent, 'sec': sec['id'],
                       'entries': [], 'rep': rep, 'repMember': rep_member,
                       'basis': basis, 'quote': quote})
        holder = groups[int(parent[1:])]['entries'] if parent else sec['entries']
        holder.append(['group', gid])
        return gid

    def place(name, gid, line_no, item_no):
        notes[name] = {'sec': sec['id'], 'group': gid, 'line': line_no, 'item': item_no}
        holder = groups[int(gid[1:])]['entries'] if gid else sec['entries']
        holder.append(['note', name])

    for no, line in enumerate(moc_lines, 1):
        m = SEC_RE.match(line)
        if m:
            sec = {'id': m.group(1), 'title': m.group(2).strip(), 'entries': []}
            sections.append(sec)
            sub, item = None, 0
            continue
        if line.startswith('## '):
            sec = None
            continue
        if sec is None:
            continue
        b = BOLD_RE.match(line)
        if b and not BULLET_RE.match(line):
            sub = new_group(b.group(1).strip(), None)
            loc_of_line[no] = (sec['id'], f'Group: {b.group(1).strip()}')
            continue
        if BULLET_RE.match(line):
            item += 1
            loc_of_line[no] = (sec['id'], f'item {item}')
            head, tail = line.split('——', 1) if '——' in line else (line, '')
            head_notes = [t for t in dict.fromkeys(links_in(head)) if is_note(t)]
            target = sub
            lab = INLINE_LABEL_RE.match(line)
            if lab and len(head_notes) >= 2:
                target = new_group(lab.group(1).strip(), sub)
            for u in unlabeled:
                if u['line_quote'] in line:
                    target = new_group(u['rep'], sub, rep=u['rep'], rep_member=False,
                                       basis=u['basis'], quote=u['line_quote'])
            for t in head_notes:
                if t not in notes:
                    place(t, target, no, item)
            secondary += [(sec['id'], sub, t, no, item) for t in links_in(tail)]
        else:
            kind = 'callout' if line.lstrip().startswith('>') else 'paragraph'
            loc_of_line[no] = (sec['id'], kind)
            secondary += [(sec['id'], None, t, no, None) for t in links_in(line)]

    for sid, gid, t, no, it in secondary:
        if is_note(t) and t not in notes:
            sec = next(s for s in sections if s['id'] == sid)
            place(t, gid, no, it)
    if len({s['id'] for s in sections}) != len(sections):
        raise Stop('Duplicate numbered section ID')
    return sections, groups, notes, loc_of_line


def read_page_data(path):
    """Read the embedded data from a generated overview."""
    try:
        text = open(path, encoding='utf-8').read()
    except OSError:
        return None
    m = DATA_RE.search(text)
    if not m:
        return None
    try:
        return json.loads(m.group(1).replace('<\\/', '</'))
    except ValueError:
        return None


def out_path(root, moc_rel, moc):
    domain = moc_rel.split('/', 1)[0]
    return os.path.join(root, domain, 'Interactive', moc + SUFFIX)


def build(root, moc, curation, date, vault_name, template):
    files = index_vault(root)
    if moc not in files:
        raise Stop(f'MOC not found: {moc}')
    moc_text = open(os.path.join(root, files[moc]), encoding='utf-8').read()
    moc_lines = moc_text.splitlines()
    sections, groups, notes, loc_of_line = parse_moc(moc_lines, files, curation)
    if not sections:
        raise Stop('No numbered headings found (expected `## §n Title`). '
                   'See KB-STRUCT-002.')

    def url(name):

        return ('obsidian://open?vault=' + urllib.parse.quote(vault_name) +
                '&file=' + urllib.parse.quote(files[name][:-3], safe='/') + '&paneType=tab')

    def locate(quote):
        hits = [i for i, l in enumerate(moc_lines, 1) if quote in l]
        if not hits:
            raise Stop(f'MOC quotation not found: {quote}')
        sid, what = loc_of_line.get(hits[0], ('intro', 'paragraph'))
        return {'line': hits[0], 'sec': sid, 'what': what}

    layout = curation.get('layout', {})
    if not isinstance(layout, dict):
        raise Stop('layout must be an object')
    stages, meta = layout.get('stages', []), layout.get('meta', [])
    if not isinstance(stages, list) or any(not isinstance(g, list) or not g for g in stages):
        raise Stop('Each stage must be a nonempty list of section IDs')
    if not isinstance(meta, list):
        raise Stop('meta must be a list of section IDs')
    staged = [sid for stage in stages for sid in stage]
    marked = staged + meta
    section_ids = [s['id'] for s in sections]
    if any(not isinstance(sid, str) or sid not in section_ids for sid in marked):
        raise Stop('Unknown section referenced in layout')
    if len(marked) != len(set(marked)) or staged != [sid for sid in section_ids if sid in staged]:
        raise Stop('Use document order and assign each section once')
    for group in stages:
        start = section_ids.index(group[0])
        if section_ids[start:start + len(group)] != group:
            raise Stop('Parallel stages must span adjacent sections')
    layout_source = None
    if marked:
        quote = layout.get('quote')
        if not isinstance(quote, str) or not quote.strip():
            raise Stop('Layout annotations require a source quotation')
        layout_source = locate(quote)

    by_label = {g['label']: g for g in groups}
    for r in curation.get('representatives', []):
        g = by_label.get(r['label'])
        if g is None:
            raise Stop(f'Unknown group: {r["label"]}')
        if r['rep'] not in notes or notes[r['rep']]['group'] != g['id']:
            raise Stop(f'Representative {r["rep"]} is not a direct member of {r["label"]}')
        g.update(rep=r['rep'], repMember=True, basis=r['basis'], quote=r.get('quote'))
    for g in groups:
        if g['quote']:
            g['quoteLoc'] = locate(g['quote'])
        if g['rep'] and not g['repMember']:
            if g['rep'] not in files:
                raise Stop(f'Representative not found: {g["rep"]}')
            g['repUrl'] = url(g['rep'])

    links = {}
    for n in notes:
        for no, line in enumerate(open(os.path.join(root, files[n]), encoding='utf-8').read().splitlines(), 1):
            for t in links_in(line):
                if t in notes and t != n:
                    links.setdefault((n, t), [])
                    if no not in links[(n, t)]:
                        links[(n, t)].append(no)

    relations = []
    for r in curation.get('relations', []):
        for end in (r['a'], r['b']):
            if end not in notes:
                raise Stop(f'Relation endpoint is missing from the sections: {end}')
        relations.append({'a': r['a'], 'b': r['b'], 'dir': r['dir'], 'source': r['source'],
                          'quote': r['quote'], 'loc': locate(r['quote']),
                          'linked': (r['a'], r['b']) in links or (r['b'], r['a']) in links})
    hubs = []
    for h in curation.get('hubs', []):
        if h['note'] not in notes:
            raise Stop(f'Hub is missing from the sections: {h["note"]}')
        hubs.append({'note': h['note'], 'quote': h['quote'], 'loc': locate(h['quote'])})

    covered = {tuple(sorted((r['a'], r['b']))) for r in relations}
    pairs = {tuple(sorted(k)) for k in links}
    deg = {n: 0 for n in notes}
    for x, y in pairs:
        deg[x] += 1
        deg[y] += 1
    note_data = {}
    for i, (n, info) in enumerate(notes.items()):
        note_data[n] = dict(info, id=f'n{i}', url=url(n), path=files[n], isolated=deg[n] == 0,
                            unexplained=sum(1 for p in pairs if n in p and p not in covered))
    stats = {'notes': len(notes), 'relations': len(relations), 'pairs': len(pairs),
             'unexplained': len(pairs - covered), 'isolated': sum(1 for n in notes if deg[n] == 0),
             'unlinkedRelations': sum(1 for r in relations if not r['linked'])}
    data = {
        'generator': 'tools/moc_overview.py',
        'moc': moc, 'mocUrl': url(moc), 'mocPath': files[moc], 'date': date,
        'mocSha256': hashlib.sha256(moc_text.encode('utf-8')).hexdigest(),
        'curation': curation, 'layout': layout, 'layoutSource': layout_source,
        'sections': sections, 'groups': groups, 'notes': note_data,
        'relations': relations, 'hubs': hubs,
        'links': [{'from': f, 'to': t, 'lines': ls} for (f, t), ls in sorted(links.items())],
        'stats': stats,
    }

    def count_members(g):
        return sum(1 if k == 'note' else count_members(groups[int(v[1:])]) for k, v in g['entries'])

    def render(entries):
        out = []
        for kind, key in entries:
            if kind == 'note':
                d = note_data[key]
                hub = ' <span class="hub">hub</span>' if any(h['note'] == key for h in hubs) else ''
                out.append(f'<div class="card{" iso" if d["isolated"] else ""}" id="{d["id"]}" data-note="{html.escape(key)}">'
                           f'<span class="nm">{html.escape(key)}</span>{hub}'
                           f'<a class="open" href="{html.escape(d["url"])}" title="Open in Obsidian">Open</a></div>')
            else:
                g = groups[int(key[1:])]
                rep = ''
                if g['rep']:
                    rep_url = g.get('repUrl') or note_data[g['rep']]['url']
                    rep = f'<div class="rep">Representative: <a href="{html.escape(rep_url)}">{html.escape(g["rep"])}</a></div>'
                out.append(f'<div class="grp" id="{g["id"]}"><div class="gh">'
                           f'<button class="tg" type="button" aria-label="Expand or collapse">▾</button>'
                           f'<span class="gl">{html.escape(g["label"])}</span>'
                           f'<span class="gc">{count_members(g)} notes</span>{rep}</div>'
                           f'<div class="gb">{render(g["entries"])}</div></div>')
        return ''.join(out)

    cols = ''.join(f'<section class="col" data-sec="{s["id"]}"><h2>{s["id"]} {html.escape(s["title"])}</h2>'
                   f'{render(s["entries"])}</section>' for s in sections)
    st = stats
    page = (open(template, encoding='utf-8').read()
            .replace('{{TITLE}}', html.escape(f'{moc} overview'))
            .replace('{{MOC}}', html.escape(moc))
            .replace('{{MOC_URL}}', html.escape(data['mocUrl']))
            .replace('{{DATE}}', date)
            .replace('{{SHA}}', data['mocSha256'][:12])
            .replace('{{STATS}}', html.escape(
                f'{st["notes"]} notes · {st["relations"]} MOC relations '
                f'({st["unlinkedRelations"]} without a note link) · {st["pairs"]} linked pairs '
                f'({st["unexplained"]} without a MOC explanation) · {st["isolated"]} isolated notes'))
            .replace('{{COLUMNS}}', cols)
            .replace('{{DATA}}', json.dumps(data, ensure_ascii=False).replace('</', '<\\/')))
    summary = {'sections': [(s['id'], len(s['entries'])) for s in sections],
               'groups': [(g['label'], count_members(g), g['rep']) for g in groups], 'stats': st}
    return page, files[moc], summary


def embed_line(moc):
    return f'![[{moc}{SUFFIX}|height: 640px]]'


def insert_embed(text, moc):
    """Insert the embed once, keeping BOM and line endings."""
    if f'![[{moc}{SUFFIX}' in text:
        return None, None
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(nl)
    start = 0
    if lines and lines[0].lstrip('﻿').strip() == '---':
        for j in range(1, len(lines)):
            if lines[j].strip() == '---':
                start = j + 1
                break
    rest = start
    while rest < len(lines) and lines[rest].strip() == '':
        rest += 1
    if start:
        new = lines[:start] + ['', embed_line(moc), ''] + lines[rest:]
        line_no = start + 2
    else:
        bom = '﻿' if lines and lines[0].startswith('﻿') else ''
        body = lines[rest:]
        if body and bom:
            body[0] = body[0].lstrip('﻿')
        new = [bom + embed_line(moc), ''] + body
        line_no = 1
    return nl.join(new), line_no


def existing_pages(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, '*', 'Interactive', '*' + SUFFIX))):
        d = read_page_data(p)
        if d and d.get('generator') == 'tools/moc_overview.py':
            out.append(d['moc'])
    return out


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Generate a radial MOC overview')
    ap.add_argument('mocs', nargs='*', help='MOC names without .md')
    ap.add_argument('--all', action='store_true', help='rebuild previously generated overviews')
    ap.add_argument('--curation', help='reviewed curation JSON for a single MOC')
    ap.add_argument('--preview', action='store_true', help='write a preview to the system temporary directory')
    ap.add_argument('--embed', action='store_true',
                    help='insert a missing embed after the frontmatter (dry run with --preview)')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--root', default=os.path.dirname(HERE), help='vault root (defaults to the parent of tools/)')
    ap.add_argument('--vault-name', default=None, help='vault name for Obsidian links')
    ap.add_argument('--template', default=os.path.join(HERE, 'moc_overview_template.html'))
    a = ap.parse_args(argv)

    root = os.path.abspath(a.root)
    vault_name = a.vault_name or os.path.basename(root)
    mocs = existing_pages(root) if a.all else a.mocs
    if not mocs:
        ap.error('supply a MOC name or --all')
    if a.curation and len(mocs) != 1:
        ap.error('--curation requires one MOC')

    failed = 0
    files = index_vault(root)
    for moc in mocs:
        try:
            if moc not in files:
                raise Stop(f'MOC not found: {moc}')
            target = out_path(root, files[moc], moc)
            if a.curation:
                curation = json.load(open(a.curation, encoding='utf-8'))
            else:
                d = read_page_data(target)
                if not d or 'curation' not in d:
                    raise Stop(f'{os.path.relpath(target, root)} has no saved curation. Supply --curation for the first build.')
                curation = d['curation']
            page, moc_rel, summary = build(root, moc, curation, a.date, vault_name, a.template)
            if a.embed:
                moc_file = os.path.join(root, moc_rel)
                with open(moc_file, encoding='utf-8', newline='') as f:
                    original = f.read()
                new_text, line_no = insert_embed(original, moc)
                if new_text is None:
                    print(f'  Embed already present in {moc_rel}')
                elif a.preview:
                    print(f'  Preview: {moc_rel} line {line_no}: {embed_line(moc)}')
                else:
                    with open(moc_file, 'w', encoding='utf-8', newline='') as f:
                        f.write(new_text)
                    print(f'  Inserted at {moc_rel} line {line_no}: {embed_line(moc)}')

                    page, moc_rel, summary = build(root, moc, curation, a.date, vault_name, a.template)
            if a.preview:
                target = os.path.join(tempfile.gettempdir(), 'moc-overview', moc + SUFFIX)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'w', encoding='utf-8', newline='\n') as f:
                f.write(page)
            print(f'Wrote {target} ({len(page.encode("utf-8")) / 1024:.0f} KB)')
            print('  Sections:', summary['sections'])
            print('  Groups:', summary['groups'])
            print('  Counts:', summary['stats'])
        except Stop as e:
            failed += 1
            print(f'Stopped ({moc}): {e}', file=sys.stderr)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
