#!/usr/bin/env python3
"""Generate one detail page per node and per edge from bib.json + refs.json,
and graph.js, the graph the figure in app.js draws.

Each page is a citation record, not an essay: what the item is, and which
paper establishes each claim about it, with a DOI and the theorem or lemma
that was actually checked.

    python3 make-pages.py            # (re)write every nodes/*.html and edges/*.html,
                                     # claims.html, the kinds of claim,
                                     # and claims/<kind>.html, every claim of one kind
    python3 make-pages.py --check    # write nothing; compare every output with the file
                                     # on disk, and report coverage
    python3 make-pages.py --prune    # also delete generated files nothing generates now

Both exit with status 1 when the data has a problem or an output was not
generated, so a commit hook or CI job can run --check. --check also exits 1
when a generated file is missing, differs from what the data gives, or is
left over.

Pages are fully derived from the JSON files, so editing an attribution, a
measure or a relation means editing refs.json and re-running this. refs.json
says what the graph is: its measures in figure order, which are derived upper
bounds, what each edge states, and how hard each measure is to compute. It is
written to graph.js for the browser; app.js holds only how the graph is drawn.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN_MARK = 'data-generated="true"'
CLAIMS_PAGE = 'claims.html'
CLAIMS_SUBDIR = 'claims'
FAMILIES_PAGE = 'families.html'
FAMILIES_SUBDIR = 'families'
FAMILIES_JS = 'families.js'

HERE_PAGE = 'here'    # claims/here.html: the claims worked out on this site

KIND_LABEL = {
    'definition': 'Definition',
    'introduced': 'Introduced by',
    'reachable':  'Reachability',
    'access':     'Access',
    'search':     'Indexed search',
    'bound':      'Establishes the bound',
    'derived':    'Follows from',
    'separation': 'Separation',
    'none':       'No separation',
    'tight':      'Tightness',
    'compute':    'Computing it',
    'open':       'Open',
    'sensitivity-edit': 'Sensitivity to edits',
    'sensitivity':'Sensitivity to reversal',
    'sensitivity-op':   'Sensitivity, other operations',
}
# On a measure's page the three sensitivity rows come in this order.
SENSITIVITY_ORDER = ('sensitivity-edit', 'sensitivity', 'sensitivity-op')
# One line per badge: on claims.html, and under the heading of its own page.
KIND_DESC = {
    'definition': 'What the measure is, in the words and notation of the source cited.',
    'introduced': 'Who defined the measure, or first studied it as a measure of repetitiveness.',
    'reachable':  'Whether every string can be encoded in $O(X)$ space.',
    'access':     'Whether any symbol of the string can be read efficiently within $O(X)$ space.',
    'search':     'Whether pattern occurrences can be found efficiently within $O(X)$ space.',
    'bound':      'The result that proves an upper bound for every string.',
    'derived':    'A bound with no proof of its own, obtained by combining other results or by arithmetic.',
    'separation': 'A family of strings on which one side is asymptotically smaller than the other.',
    'none':       'Edges for which no separating family is known, or none can exist.',
    'tight':      'A matching lower bound: strings on which an upper bound is reached.',
    'compute':    'How hard the measure is to compute.',
    'open':       'What is not known yet, including one bound the figure draws that has no published proof.',
    'sensitivity': 'How much the measure can change when the string is reversed.',
    'sensitivity-edit': 'How much the measure can change after a single insertion, deletion or substitution.',
    'sensitivity-op':   'How the measure behaves under other operations, such as morphisms, '
                        'reordering the alphabet, or appending a character.',
}
KIND_CLASS = {
    'definition': 'prov--primary',
    'introduced': 'prov--primary', 'reachable': 'prov--status',
    'access': 'prov--status', 'search': 'prov--status',
    'bound': 'prov--primary', 'derived': 'prov--status',
    'separation': 'prov--primary', 'none': 'prov--open',
    'tight': 'prov--primary',
    'compute': 'prov--primary',
    'open': 'prov--open',
    'sensitivity': 'prov--status',
    'sensitivity-edit': 'prov--status',
    'sensitivity-op': 'prov--status',
}

PAGE = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="{up}styles.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" crossorigin="anonymous"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" crossorigin="anonymous"></script>
<script defer src="{up}math.js"></script>
</head>
<body>
<article class="prose" {mark}>

  <a class="backlink" href="{up}index.html">Back to visualization</a>

  <h1>{heading}</h1>
{subtitle}{gloss}
{facts}
  <h2>References</h2>
  <ol class="refs">
{bibitems}  </ol>

  <p style="margin-top:1.6rem"><a class="backlink" href="{up}index.html">Back to visualization</a></p>

</article>

</body>
</html>
'''


def esc(s):
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def m(tex):
    """Wrap a TeX fragment for KaTeX, tolerating $...$ already around it."""
    return '\\(' + esc(tex.replace('$', '').strip()) + '\\)'


def mathify(text):
    """Escape HTML, then turn $...$ spans into KaTeX inline math.

    Splits on *unescaped* $ only. Several entries contain \\$ for a literal
    dollar — the string-terminator sentinel, as in a^{n-1}\\$ — and treating
    that as a delimiter flips the math/prose parity for the whole rest of the
    string. Inside math \\$ is left alone (KaTeX renders it as a dollar);
    in prose it collapses to a plain $.
    """
    out = []
    for i, part in enumerate(re.split(r'(?<!\\)\$', text)):
        esc_part = esc(part)
        out.append('\\(' + esc_part + '\\)' if i % 2
                   else esc_part.replace('\\$', '$'))
    return ''.join(out)


LINK_RE = re.compile(r'\[([^\]]+)\]\(((nodes|edges|families)/([\w-]+)\.html)\)')


def prose_links(text, up=''):
    """mathify, with [label](nodes/x.html), [label](edges/x-y.html) and
    [label](families/x.html) turned into links to pages of this site. The
    paths are from the site's top folder; `up` is the way there from the
    page the text is on ('../' from a detail page)."""
    out, at = [], 0
    for mt in LINK_RE.finditer(text):
        out.append(mathify(text[at:mt.start()]))
        out.append(f'<a href="{up}{mt.group(2)}">{mathify(mt.group(1))}</a>')
        at = mt.end()
    out.append(mathify(text[at:]))
    return ''.join(out)


TEX_TEXT = {
    '\\delta': 'δ', '\\gamma': 'γ', '\\chi': 'χ', '\\nu': 'ν', '\\ell': 'ℓ',
    '\\sigma': 'σ', '\\Gamma': 'Γ', '\\Theta': 'Θ', '\\Omega': 'Ω',
    '\\leftrightarrow': '<->', '\\dashrightarrow': '-->', '\\to': '->',
    '\\le': '<=', '\\ge': '>=', '\\log': 'log', '\\max': 'max',
}


def plain(heading):
    """Readable plain text for <title>: drop math delimiters, name the symbols."""
    t = heading.replace('\\(', '').replace('\\)', '').replace('$', '')
    for k, v in sorted(TEX_TEXT.items(), key=lambda kv: -len(kv[0])):
        t = t.replace(k, v)
    t = re.sub(r'[{}_^]', '', t)
    return re.sub(r'\s+', ' ', t).strip()


TIP_TEXT = sorted({
    '\\leftrightarrow': '↔', '\\dashrightarrow': '⇢', '\\approx': '≈', '\\Theta': 'Θ',
    '\\Omega': 'Ω', '\\delta': 'δ', '\\gamma': 'γ', '\\chi': 'χ', '\\nu': 'ν', '\\ell': 'ℓ',
    '\\sigma': 'σ', '\\varphi': 'φ', '\\mu': 'μ', '\\rho': 'ρ', '\\sqrt': '√', '\\cdots': '⋯',
    '\\ldots': '…', '\\dots': '…', '\\cdot': '·', '\\mid': '|', '\\prec': '≺', '\\to': '→', '\\le': '≤',
    # Escaped braces are set braces: kept through the stripping of TeX groups.
    '\\ge': '≥', '\\in': '∈', '\\,': ' ', '\\{': '\x04', '\\}': '\x05', '\\#': '#',
    '\\lfloor': '⌊', '\\rfloor': '⌋', '\\lceil': '⌈', '\\rceil': '⌉', '\\frac12': '½',
}.items(), key=lambda kv: -len(kv[0]))


def tip(text):
    """Plain text for a tooltip: math delimiters dropped, symbols and simple
    exponents written out, so that 2^{k} reads 2^(k) and \\log^2 n reads log² n."""
    t = text.replace('\\$', '\x03').replace('$', '').replace('\x03', '$')
    t = re.sub(r'\\(?:mathcal|mathrm|text)\{([^}]*)\}', r'\1', t)
    t = re.sub(r'\^\{2\}|\^2(?![0-9])', '²', t)
    t = re.sub(r'\^\{([^}]*)\}', r'^(\1)', t)
    # s_{k-2} reads s_(k-2); a plain subscript such as z_{no} stays z_no.
    t = re.sub(r'_\{([^}]*)\}', lambda mt: ('_(%s)' if re.search(r'[-+ ]', mt.group(1))
                                            else '_%s') % mt.group(1), t)
    t = re.sub(r'\\log(?=[A-Za-z\\])', ' log ', t).replace('\\log', ' log')
    for k, v in TIP_TEXT:
        t = t.replace(k, v)
    t = re.sub(r'\\([A-Za-z]+)', r'\1', t)
    t = re.sub(r'([(⌊⌈])\s+', r'\1', t.replace('{', '').replace('}', ''))
    t = t.replace('\x04', '{').replace('\x05', '}')
    return re.sub(r'\s+', ' ', t).replace('/ log', '/log').strip()


def cite_html(c, bib, num):
    """`[n] — Thm. 4`. The marker and its dash are glued together, but the
    `where` text itself wraps: several of these name more than one result, and
    a nowrap Source column starves the Statement column next to it."""
    b = bib[c['key']]
    marker = f'<span style="white-space:nowrap"><a href="#ref{num}">[{num}]</a>'
    if not c.get('where'):
        return marker + '</span>'
    return f'{marker} —</span> {mathify(c["where"])}'


def sub_html(subtitle):
    """The line under a page's heading, or nothing."""
    return f'  <p class="subtitle">{subtitle}</p>\n' if subtitle else ''


def table_html(t):
    """The small table of a row: `cols` heads the columns, and each of `rows`
    is a label and its cells. A single cell is one value for a single edit,
    not given separately for each column: it spans them, centred on a line
    drawn across them, so that it does not read as the first column's alone.
    It is not repeated in each column, which would claim it for each kind of
    edit; a lower bound shown by one example holds only for the kind of edit
    the example uses. When no row gives the columns values of their own, they
    are one column, headed "one edit"."""
    cols = t.get('cols')
    if cols and len(cols) > 1 and all(len(cells) == 1 for _, cells in t['rows']):
        cols = ['one edit']
    n = len(cols) if cols else 1
    head = ('<thead><tr><th></th>' + ''.join(f'<th scope="col">{mathify(c)}</th>' for c in cols)
            + '</tr></thead>') if cols else ''
    rows = []
    for label, cells in t['rows']:
        if len(cells) == 1 and n > 1:
            tds = (f'<td colspan="{n}" class="sens-all" title="One value for a single edit, '
                   f'not given separately for {and_list(cols)}">'
                   f'<span class="sens-all-line"><span>{mathify(cells[0])}</span></span></td>')
        else:
            tds = ''.join(f'<td>{mathify(c)}</td>' for c in cells)
        rows.append(f'<tr><th scope="row">{mathify(label)}</th>{tds}</tr>')
    return f'<table class="sens">{head}<tbody>{"".join(rows)}</tbody></table>'


def statement_html(f, up):
    """The Statement column of one claim: its table, if any, then its text."""
    return (table_html(f['table']) if f.get('table') else '') + prose_links(f.get('text', ''), up)


def here_anchor(iid, it, f):
    """The place on claims/here.html of a claim worked out on this site."""
    same = [g for g in it['facts'] if g.get('here') and g['kind'] == f['kind']]
    i = next(j for j, g in enumerate(same) if g is f)
    return f'{iid}-{f["kind"]}' + (f'-{i + 1}' if i else '')


def build(item, kind_word, bib, heading, subtitle, iid='', status=None):
    """A detail page. `status`, for a node, is its shade in the figure and the
    rows that say what no row of refs.json states (see status_rows)."""
    facts = list(item['facts'])
    if status:
        facts = place_status_rows(facts, status['own'], status['extra'])
    # collect the bibliography for this page in first-appearance order
    order, seen = [], set()
    for f in facts:
        for c in f.get('cites', []):
            if c['key'] not in seen:
                seen.add(c['key'])
                order.append(c['key'])
    numof = {k: i + 1 for i, k in enumerate(order)}

    # An edge's gloss is set off under its heading; a derived upper bound's
    # is the line under its heading, passed in as `subtitle`.
    gloss = ''
    if item.get('gloss') and kind_word == 'edge':
        gloss = f'  <p class="statement">{mathify(item["gloss"])}</p>\n'

    rows = []
    for f in facts:
        label = f.get('label') or KIND_LABEL.get(f['kind'], f['kind'])
        klass = KIND_CLASS.get(f['kind'], 'prov--status')
        cell = statement_html(f, '../')
        here = (f'../{CLAIMS_SUBDIR}/{HERE_PAGE}.html#{here_anchor(iid, item, f)}'
                if f.get('here') else None)
        # Each badge links to its page in claims/, where every claim of the
        # same kind is listed together.
        rows.append(
            f'      <tr><td><a class="prov {klass}" href="../{CLAIMS_SUBDIR}/{f["kind"]}.html" '
            f'title="Every claim of this kind">{label}</a></td>'
            f'<td>{cell}</td>'
            f'<td style="min-width:11rem">{source_cell(f, bib, numof, here)}</td></tr>')
    noun = 'measure' if kind_word == 'node' else 'edge'
    # The column heads are for screen readers: the badges and the citations
    # say what their columns are.
    facts_html = ('  <div class="table-scroll">\n  <table class="bounds bounds--detail">\n'
                  f'    <caption class="sr-only">Claims about this {noun}, with their sources</caption>\n'
                  '    <thead class="sr-only"><tr><th>Claim</th><th>Statement</th><th>Source</th></tr></thead>\n'
                  '    <tbody>\n' + '\n'.join(rows) + '\n    </tbody>\n  </table>\n  </div>\n')

    return PAGE.format(title=esc(plain(heading)), mark=GEN_MARK, up='../', heading=heading,
                       subtitle=sub_html(subtitle), gloss=gloss, facts=facts_html,
                       bibitems=bib_items(order, numof, bib))


def source_cell(f, bib, numof, here=None):
    """The Source column of one claim: its citations, numbered for this page.
    `here` is the link for a claim worked out on this site."""
    cites = ' · '.join(cite_html(c, bib, numof[c['key']]) for c in f.get('cites', []))
    # A status row the generator adds: it follows from another row or an edge.
    if f.get('follows'):
        return f'<span class="muted">follows from {f["follows"]}</span>'
    # A claim no paper states: tagged, with the results its argument uses.
    if f.get('here'):
        part = '' if f['here'] is True else f' ({mathify(f["here"])})'
        tag = (f'<a class="prov prov--here" href="{here}" title="Every claim worked out on this site">'
               f'derived here</a>{part}')
        return tag + (f' from {cites}' if cites else '')
    # `unresolved` records that no source consulted establishes the claim —
    # distinct from a claim that follows from the definitions and so needs no
    # citation. A fact can carry both: g -> glog cites the published weaker
    # result and still flags that the stated bound is unpublished, so the
    # marker is appended to the citations rather than replacing them.
    if f.get('unresolved'):
        cites += ('<span style="display:block;margin-top:.35em">'
                  '<span class="prov prov--open">unresolved</span></span>'
                  '<span style="display:block;color:#5c5852;font-size:0.86em;'
                  f'white-space:normal;max-width:15rem">{mathify(f["unresolved"])}</span>')
    elif not cites:
        cites = '<span style="color:#5c5852">follows from the definitions</span>'
    return cites


def bib_items(order, numof, bib):
    """The numbered reference list at the foot of a page."""
    items = ''
    for k in order:
        b = bib[k]
        n = numof[k]
        link = (f'<a href="https://doi.org/{b["doi"]}">doi:{b["doi"]}</a>' if b.get('doi')
                else (f'<a href="{b["url"]}">{b["url"]}</a>' if b.get('url') else 'no DOI'))
        # `note` carries per-work caveats that used to live in the page footer —
        # notably that the survey's section and figure numbers are the arXiv
        # version's, which is what every `where` on this page refers to.
        note = (f'<span style="display:block;color:#5c5852;font-size:.88em">'
                f'{esc(b["note"])}</span>' if b.get('note') else '')
        items += (f'    <li id="ref{n}">{esc(b["authors"])}. <em>{esc(b["title"])}</em>. '
                  f'{esc(b["venue"])}, {b["year"]}. {link}{note}</li>\n')
    return items


def edge_math(e, refs):
    """('edge' or 'relation', the edge as KaTeX), e.g. ('edge', '\\(s \\to \\chi\\)')."""
    a = refs['nodes'][e['from']]['claim'].split('—')[0].strip()
    b = refs['nodes'][e['to']]['claim'].split('—')[0].strip()
    if e['relation'] == 'Theta':
        return 'relation', m(a.replace('$', '') + ' = \\Theta(' + b.replace('$', '') + ')')
    arrow = ('\\leftrightarrow' if e['relation'] == 'incomparable'
             else '\\to' if e['relation'] == 'O' else '\\dashrightarrow')
    return 'edge', m(a + ' ' + arrow + ' ' + b)


def node_name(it):
    """('$z$', 'size of the Lempel–Ziv parse') from a node's `claim`; name may be ''."""
    sym, _, name = it['claim'].partition('—')
    return sym.strip(), name.strip()


def build_claims(refs, bib, nodes, edges, derived, order, family_ids=()):
    """claims.html, the kinds of claim, and
    one page per badge, claims/<kind>.html, with every claim of that kind.

    On a kind's page measures are listed left to right as they sit in the
    figure (the order of refs.json), then the derived upper bounds the same
    way, then edges by the places of their two ends in that order. References are numbered for each page. The
    separating families have pages of their own (families.html); `family_ids`
    lets an old link to their section of claims.html find them there, as
    `kinds` does for a kind's old section.
    """
    measures = sorted((n for n in nodes if n not in derived), key=order.get)
    bounds = sorted((n for n in nodes if n in derived), key=order.get)
    items = []
    ids = {}     # id(item) -> its id in refs.json, for the anchors of claims/here.html
    for grp in ('nodes', 'edges'):
        for iid, it in refs[grp].items():
            ids[id(it)] = iid
    for n in measures + bounds:
        if n not in refs['nodes']:
            continue
        sym, name = node_name(refs['nodes'][n])
        # The name shows on hover, so a symbol in a claim table can be read
        # without going to its definition.
        title = f' title="{esc(name).replace(chr(34), "&quot;")}"' if name else ''
        items.append((f'nodes/{n}.html', m(sym), refs['nodes'][n], title))
    for e in sorted(edges, key=lambda e: (order[e['from']], order[e['to']])):
        if e['id'] in refs['edges']:
            items.append((f'edges/{e["id"]}.html', edge_math(e, refs)[1], refs['edges'][e['id']], ''))
    used = {f['kind'] for _, _, it, _ in items for f in it['facts']}
    kinds = [k for k in KIND_LABEL if k in used] + sorted(used - set(KIND_LABEL))
    groups = {k: [] for k in kinds}
    made_here = []
    for href, name, it, title in items:
        for f in it['facts']:
            anchor = here_anchor(ids[id(it)], it, f) if f.get('here') else None
            groups[f['kind']].append((href, name, title, f, anchor))
            if anchor:
                made_here.append((href, name, title, f, anchor))

    total = sum(len(g) for g in groups.values())

    def kind_badge(k, href, current=False):
        cur = ' aria-current="page"' if current else ''
        return (f'<a class="prov {KIND_CLASS.get(k, "prov--status")}" href="{href}"{cur}>'
                f'{KIND_LABEL.get(k, k)}</a>')

    # One page per badge, which is where a badge on a detail page leads. Its
    # references are numbered for it, so a citation's entry is a short scroll
    # away. A row of every badge at the top moves between the kinds.
    pages = {}
    for k in kinds:
        label = KIND_LABEL.get(k, k)
        n = len(groups[k])
        order, numof = [], {}
        for *_, f, _a in groups[k]:
            for c in f.get('cites', []):
                if c['key'] not in numof:
                    order.append(c['key'])
                    numof[c['key']] = len(order)
        nav = ('  <ul class="claim-index" aria-label="Every kind of claim">\n' + ''.join(
            f'    <li>{kind_badge(j, f"{j}.html", j == k)} {len(groups[j])}</li>\n'
            for j in kinds) + '  </ul>\n')
        rows = '\n'.join(
            f'      <tr><td><a href="../{href}"{title}>{name}</a></td>'
            f'<td>{statement_html(f, "../")}</td>'
            f'<td style="min-width:11rem">'
            f'{source_cell(f, bib, numof, f"{HERE_PAGE}.html#{anchor}" if anchor else None)}</td></tr>'
            for href, name, title, f, anchor in groups[k])
        table = ('  <div class="table-scroll">\n  <table class="bounds">\n'
                 f'    <caption class="sr-only">Claims with the badge {label}</caption>\n'
                 '    <thead><tr><th>Measure or edge</th><th>Statement</th><th>Source</th></tr></thead>\n'
                 '    <tbody>\n' + rows + '\n    </tbody>\n  </table>\n  </div>\n')
        desc = f'{mathify(KIND_DESC[k])} ' if k in KIND_DESC else ''
        subtitle = (f'{desc}{n} claim{"" if n == 1 else "s"}, from the detail pages; each name '
                    'links to the page its claim comes from.'
                    + ('' if k == 'definition' else ' The definitions of the measures are '
                       'under <a href="definition.html">Definition</a>.'))
        pages[k] = PAGE.format(title=esc(f'{label}: every claim of this kind'), mark=GEN_MARK,
                               up='../', heading=esc(label), subtitle=sub_html(subtitle), gloss=nav,
                               facts=table, bibitems=bib_items(order, numof, bib))

    # claims/here.html, where a "derived here" tag leads: every claim that no
    # paper cited here states, with its argument and the results it uses.
    order, numof = [], {}
    for *_, f, _a in made_here:
        for c in f.get('cites', []):
            if c['key'] not in numof:
                order.append(c['key'])
                numof[c['key']] = len(order)
    rows = []
    for href, name, title, f, anchor in made_here:
        part = ('' if f['here'] is True else
                f'<p class="muted">Derived here: {mathify(f["here"])}. The rest of the row is from its sources.</p>')
        cites = ' · '.join(cite_html(c, bib, numof[c['key']]) for c in f.get('cites', []))
        rows.append(
            f'      <tr id="{anchor}"><td><a href="../{href}"{title}>{name}</a><br>'
            f'{kind_badge(f["kind"], f["kind"] + ".html")}</td>'
            f'<td>{statement_html(f, "../")}{part}</td>'
            f'<td style="min-width:11rem">{cites}</td></tr>')
    n_follow = len(groups.get('derived', []))
    here_sub = ('Claims that no paper cited on this site states. Each was worked out here from the '
                f'results in its last column, and has not been refereed. {len(made_here)} claims, from the '
                f'detail pages. Not listed: the {n_follow} one-step consequences under '
                f'<a href="derived.html">{KIND_LABEL["derived"]}</a>, and the values on the '
                f'<a href="../{FAMILIES_PAGE}">separating families</a> that their own pages mark as '
                'assembled here or derived.')
    here_table = ('  <div class="table-scroll">\n  <table class="bounds">\n'
                  '    <caption class="sr-only">Claims worked out on this site</caption>\n'
                  '    <thead><tr><th>Measure or edge</th><th>Claim and argument</th><th>Uses</th></tr></thead>\n'
                  '    <tbody>\n' + '\n'.join(rows) + '\n    </tbody>\n  </table>\n  </div>\n')
    here_page = PAGE.format(title='Derived here: claims worked out on this site', mark=GEN_MARK,
                            up='../', heading='Derived here', subtitle=sub_html(here_sub), gloss='',
                            facts=here_table, bibitems=bib_items(order, numof, bib))
    here_note = (f'  <p class="kind-desc">Some of these claims are not from a paper: they were '
                 f'worked out on this site, are tagged <span class="prov prov--here">derived here</span> '
                 f'where they appear, and are listed together on '
                 f'<a href="{CLAIMS_SUBDIR}/{HERE_PAGE}.html">Derived here</a>.</p>\n')

    # claims.html: the kinds, each with what it records. It cites nothing
    # itself. The definitions of the measures are the kind Definition.
    kinds_table = ('  <div class="table-scroll">\n  <table class="bounds">\n'
                   '    <caption class="sr-only">The kinds of claim</caption>\n'
                   '    <thead><tr><th>Kind</th><th>What it records</th></tr></thead>\n'
                   '    <tbody>\n' + '\n'.join(
        f'      <tr><td>{kind_badge(k, f"{CLAIMS_SUBDIR}/{k}.html")}</td>'
        f'<td>{mathify(KIND_DESC.get(k, ""))}</td></tr>'
        for k in kinds) + '\n    </tbody>\n  </table>\n  </div>\n')
    heading = 'All results, by type'
    subtitle = ('The claims from the detail pages, on one page for each badge in their '
                'Claim column. The separating families, '
                f'with how each measure grows on them, have <a href="{FAMILIES_PAGE}">a page of '
                'their own</a>.')
    html = PAGE.format(title=heading, mark=GEN_MARK, up='', heading=heading, subtitle=sub_html(subtitle),
                       gloss='', facts=kinds_table + here_note,
                       bibitems='')
    no_refs = '  <h2>References</h2>\n  <ol class="refs">\n  </ol>\n'
    assert html.count(no_refs) == 1
    html = html.replace(no_refs, '')
    # The kinds, and before them the families, used to be sections of this
    # page. A link to one of their anchors goes on to the same place now.
    forward = (
        '<script>\n'
        '/* Each kind moved to claims/<kind>.html; the separating families to\n'
        '   families.html and families/<id>.html. */\n'
        '(function () {\n'
        f'  var kinds = {json.dumps(kinds)};\n'
        f'  var fams = {json.dumps(list(family_ids))};\n'
        "  var h = location.hash.slice(1), to = null;\n"
        f"  if (kinds.indexOf(h) >= 0) to = '{CLAIMS_SUBDIR}/' + h + '.html';\n"
        f"  if (h === 'definitions') to = '{CLAIMS_SUBDIR}/definition.html';\n"
        "  fams.forEach(function (f) {\n"
        "    if (h === 'values-' + f || h === 'family-' + f) to = 'families/' + f + '.html';\n"
        "    else if (h.indexOf('v-' + f + '-') === 0) to = 'families/' + f + '.html#' + h;\n"
        "  });\n"
        "  if (!to && (h === 'families' || h === 'family-values' || h === 'family-sources'))\n"
        "    to = 'families.html' + (h === 'family-values' ? '#family-values' : '');\n"
        "  if (!to && (h === 'family-list' || h === 'family-variants' || h.indexOf('variant-') === 0))\n"
        "    to = 'families.html#' + h;\n"
        "  if (to) location.replace(to);\n"
        '})();\n'
        '</script>\n')
    html = html.replace('</body>', forward + '</body>', 1)
    return html, pages, total, len(kinds), here_page, len(made_here)


def family_rows(refs, edges):
    """Every separation row with its family: (edge, row index, family id,
    smaller end, larger end). A row covering both directions yields two."""
    out = []
    by_id = {e['id']: e for e in edges}
    for eid, it in refs['edges'].items():
        e = by_id.get(eid)
        if not e:
            continue
        for i, f in enumerate(it['facts']):
            if f['kind'] != 'separation':
                continue
            fams = f.get('family') or []
            fams = [fams] if isinstance(fams, str) else fams
            larger = f.get('larger', e['to'])
            pairs = ([(e['from'], e['to']), (e['to'], e['from'])] if larger == 'both'
                     else [(e['to'] if larger == e['from'] else e['from'], larger)])
            for fam in fams:
                for small, big in pairs:
                    out.append((e, i, fam, small, big))
    return out


def family_profiles(fam, refs, nodes, edges, derived, bib, problems):
    """What is known about every measure on each family that gives `values`.

    A value says how one measure grows on the family, from a source (`cites`)
    or from the definitions (`how` alone). Three relations that hold for every
    string then carry the values to the other measures:

      * a solid arrow X -> Y is X = O(Y), so an upper bound on Y is one on X
        and a lower bound on X is one on Y (the double line s = Theta(b) is an
        arrow each way);
      * where delta = Theta(1), an arrow from a measure into delta log(n/delta)
        or one of its relatives is an upper bound in n alone (`atConstantDelta`);
      * no measure exceeds O(n).

    Returns {family: {node: cell}}. A cell has `lo` and `hi`, indices into
    fam['scale'] (0 and the last index when nothing better is known), their
    sources `lsrc` and `hsrc`, and `kind`:

      paper     every bound shown is stated for this family in a cited source
      direct    as paper, but at least one bound rests on `how` alone
      assembled as direct, but that `how` combines results of the sources in
                `uses`, none of which states the value for this family
      derived   at least one bound shown is carried from another measure
      open     nothing beyond the trivial Omega(1) and O(n)

    A source is {'type': 'seed' | 'cap' | 'trivial', 'path': [...]}: the path
    runs along solid arrows from the smaller measure to the larger, and has
    one node when the bound is the measure's own.
    """
    scale = fam['scale']
    idx = {s['id']: i for i, s in enumerate(scale)}
    top = len(scale) - 1
    measures = [n for n in nodes if n not in derived]
    out_arrows = {n: [] for n in measures}
    for e in edges:
        if e['from'] in derived or e['to'] in derived:
            continue
        if e['relation'] in ('O', 'Theta'):
            out_arrows[e['from']].append(e['to'])
        if e['relation'] == 'Theta':
            out_arrows[e['to']].append(e['from'])
    # Shortest chain of arrows from each measure to every measure it is O() of.
    reach = {}
    for x in measures:
        paths, queue = {x: [x]}, [x]
        while queue:
            u = queue.pop(0)
            for w in out_arrows[u]:
                if w not in paths:
                    paths[w] = paths[u] + [w]
                    queue.append(w)
        reach[x] = paths
    caps = []
    for e in edges:
        at = fam.get('atConstantDelta', {}).get(e['to'])
        if e['relation'] != 'O' or e['from'] in derived or not at:
            continue
        kinds = {f['kind'] for f in refs['edges'].get(e['id'], {}).get('facts', [])}
        if 'bound' in kinds and at in idx:
            caps.append((e['from'], idx[at], e['to'], e['id']))

    out = {}
    for F in fam['families']:
        vals = F.get('values')
        if not vals:
            continue
        seed_hi = {n: [] for n in measures}
        seed_lo = {n: [] for n in measures}
        for n, specs in vals.items():
            if n not in seed_hi:
                problems.append(f'family {F["id"]}: value for unknown measure {n}')
                continue
            for spec in (specs if isinstance(specs, list) else [specs]):
                if not spec.get('cites') and not spec.get('how'):
                    problems.append(f'family {F["id"]}: {n} has neither `cites` nor `how`')
                for c in spec.get('cites', []) + spec.get('uses', []):
                    if c['key'] not in bib:
                        problems.append(f'family {F["id"]}: {n} cites unknown key {c["key"]!r}')
                # `uses` names the results an argument combines; a value a
                # source states goes in `cites`, and the two do not mix.
                if spec.get('uses') and (spec.get('cites') or not spec.get('how')):
                    problems.append(f'family {F["id"]}: {n} has `uses` with `cites`, or without `how`')
                if not any(k in spec for k in ('is', 'atMost', 'atLeast')):
                    problems.append(f'family {F["id"]}: {n} states no rate')
                for key in ('is', 'atMost', 'atLeast'):
                    if key in spec and spec[key] not in idx:
                        problems.append(f'family {F["id"]}: {n} has unknown rate {spec[key]!r}')
                for key in ('is', 'atMost'):
                    if spec.get(key) in idx:
                        seed_hi[n].append((idx[spec[key]], spec))
                for key in ('is', 'atLeast'):
                    if spec.get(key) in idx and idx[spec[key]] > 0:
                        seed_lo[n].append((idx[spec[key]], spec))

        def rank(value, path, spec):
            # Tightest first, then the shortest chain, then a cited source.
            return (value, len(path), 0 if spec is None or spec.get('cites') else 1)

        def upper(x, with_caps):
            best = (top, [x], {'type': 'trivial', 'path': [x]})
            key = (top, 99, 9)
            for y, path in reach[x].items():
                for value, spec in seed_hi[y]:
                    k = rank(value, path, spec)
                    if k < key:
                        key, best = k, (value, path, {'type': 'seed', 'path': path, 'spec': spec})
                if with_caps:
                    for m, value, bound, eid in caps:
                        if m == y:
                            k = (value, len(path) + 1, 2)
                            if k < key:
                                key, best = k, (value, path, {'type': 'cap', 'path': path,
                                                              'bound': bound, 'edge': eid})
            return best[0], best[2]

        def lower(y):
            best, key = (0, None), (0, 99, 9)
            for x in measures:
                path = reach[x].get(y)
                if not path:
                    continue
                for value, spec in seed_lo[x]:
                    k = rank(-value, path, spec)
                    if k < key:
                        key, best = k, (value, {'type': 'seed', 'path': path, 'spec': spec})
            return best

        const_delta = upper('delta', False)[0] == 0 if 'delta' in reach else False
        prof = {}
        for n in measures:
            hi, hsrc = upper(n, const_delta)
            lo, lsrc = lower(n)
            if lo > hi:
                problems.append(f'family {F["id"]}: {n} comes out at least {scale[lo]["id"]} '
                                f'and at most {scale[hi]["id"]}')
            shown = []
            if lo > 0:
                shown.append(lsrc)
            if hi < top:
                shown.append(hsrc)
            if not shown:
                kind = 'open'
            elif any(s['type'] != 'seed' or len(s['path']) > 1 for s in shown):
                kind = 'derived'
            elif any(not s['spec'].get('cites') for s in shown):
                kind = 'assembled' if any(s['spec'].get('uses') for s in shown) else 'direct'
            else:
                kind = 'paper'
            prof[n] = {'lo': lo, 'hi': hi, 'lsrc': lsrc, 'hsrc': hsrc, 'kind': kind}
        out[F['id']] = prof
    return out


def rate_tex(v, scale):
    """The growth as a list of TeX pieces: [Theta(f)], [O(f)], [Omega(f)], or
    both bounds; empty if nothing is determined."""
    lo, hi, top = v['lo'], v['hi'], len(scale) - 1
    if lo == hi:
        return [f'\\Theta({scale[lo]["tex"]})']
    parts = []
    if lo > 0:
        parts.append(f'\\Omega({scale[lo]["tex"]})')
    if hi < top:
        parts.append(f'O({scale[hi]["tex"]})')
    return parts


def rate_html(v, scale, bold=False):
    """The growth as KaTeX spans; a two-sided entry may wrap between its bounds."""
    wrap = (lambda t: '\\boldsymbol{' + t + '}') if bold else (lambda t: t)
    return ', '.join(m(wrap(t)) for t in rate_tex(v, scale))


def rate_plain(v, scale, short=False):
    """The same as plain text; `short` uses a scale entry's abbreviation."""
    lo, hi, top = v['lo'], v['hi'], len(scale) - 1
    if lo == hi:
        return f'Θ({scale[lo]["text"]})'
    parts = []
    if lo > 0:
        parts.append(f'Ω({scale[lo]["text"]})')
    if hi < top:
        parts.append(scale[hi]['short'] if short and scale[hi].get('short')
                     else f'O({scale[hi]["text"]})')
    return ', '.join(parts) or '—'


def cite_label(key, bib):
    """'Navarro, Ochoa and Prezza 2021' from a bibliography entry."""
    names = [a.strip().split()[-1] for a in bib[key]['authors'].split(',')]
    who = (names[0] + ' et al.' if len(names) > 3
           else ' and '.join([', '.join(names[:-1]), names[-1]]) if len(names) > 1 else names[0])
    return f'{who} {bib[key]["year"]}'


def node_sym(n, refs):
    """A node's symbol as TeX without delimiters, e.g. z_{no}."""
    return node_name(refs['nodes'][n])[0].replace('$', '').strip()


def node_plain(n, refs):
    """A node's symbol as plain text, e.g. z_no."""
    s = re.sub(r'_\{([^}]*)\}', r'_\1', node_sym(n, refs))
    for k, v in sorted(TEX_TEXT.items(), key=lambda kv: -len(kv[0])):
        s = s.replace(k, v)
    return re.sub(r'[{}^\\]', '', s).strip()


def split_sources(v, top):
    """How a cell's sources are laid out: ('one', src) when a single source
    accounts for the whole entry, else ('two', lower, upper)."""
    lo, hi, ls, hs = v['lo'], v['hi'], v['lsrc'], v['hsrc']
    if hi == 0:
        return 'one', hs                      # Theta(1): the lower bound is trivial
    if lo == top:
        return 'one', ls                      # Theta(n): the upper bound is trivial
    if (lo == hi and ls and ls['type'] == hs['type'] == 'seed'
            and ls['spec'] is hs['spec'] and ls['path'] == hs['path']):
        return 'one', hs
    return 'two', ls, hs


def rate_note(v, scale, refs, edges, bib, note=None):
    """Where a growth rate comes from, as plain text for a tooltip."""
    top = len(scale) - 1

    def chain(path):
        return ' → '.join(node_plain(p, refs) for p in path)

    def one(src, lower):
        if src is None:
            return ''
        if src['type'] == 'trivial':
            return 'no bound beyond O(n), which holds for every string'
        path = src['path']
        far = path[0] if lower else path[-1]
        if src['type'] == 'cap':
            claim = tip(refs['edges'][src['edge']]['claim'])
            via = f', carried along {chain(path)}' if len(path) > 1 else ''
            return f'follows from {claim} with δ = Θ(1){via}'
        if len(path) > 1:
            return f'follows from {node_plain(far, refs)} along {chain(path)}'
        spec = src['spec']
        if spec.get('cites'):
            where = '; '.join(cite_label(c['key'], bib) + (', ' + tip(c['where']) if c.get('where') else '')
                              for c in spec['cites'])
            return f'stated for this family ({where})'
        if spec.get('uses'):
            used = '; '.join(cite_label(c['key'], bib) + (', ' + tip(c['where']) if c.get('where') else '')
                             for c in spec['uses'])
            return (f'assembled here from published results ({used}), not stated in a paper: '
                    + tip(spec['how']).rstrip('.'))
        how = tip(spec['how']).rstrip('.')
        how = how[len('Immediate: '):] if how.startswith('Immediate: ') else how
        return f'immediate from the definition, not taken from a paper ({how})'

    if v['kind'] == 'open':
        text = 'Not determined by the results collected here.'
    else:
        parts = split_sources(v, top)
        if parts[0] == 'one':
            text = one(parts[1], v['lo'] == top and v['hi'] == top)
        else:
            bits = []
            if v['lo'] > 0:
                bits.append(f'Ω({scale[v["lo"]]["text"]}) ' + one(parts[1], True))
            if v['hi'] < top:
                bits.append(f'O({scale[v["hi"]]["text"]}) ' + one(parts[2], False))
            text = '; '.join(bits)
        text = text[0].upper() + text[1:] + '.'
    if note and v['lo'] != v['hi']:
        text += ' ' + tip(note)
    return text


def build_families_js(fam, profiles, rows, refs, edges, derived, bib):
    """families.js: the data app.js needs to colour the arrows and to show
    a family's rates on the nodes. Generated; edit families.json instead."""
    scale = fam['scale']
    edge_fams = {}
    for e, i, fid, small, big in rows:
        slot = edge_fams.setdefault(e['id'], {'to': [], 'from': []})
        side = 'to' if big == e['to'] else 'from'
        if fid not in slot[side]:
            slot[side].append(fid)
    by_id = {F['id']: F for F in fam['families']}
    values = {}
    for fid, prof in profiles.items():
        values[fid] = {}
        notes = by_id[fid].get('notes', {})
        for n, v in prof.items():
            exact = v['lo'] == v['hi']
            values[fid][n] = {'text': rate_plain(v, scale, short=True),
                              'level': scale[v['hi']].get('level') if exact else None,
                              'kind': v['kind'],
                              'note': rate_note(v, scale, refs, edges, bib, notes.get(n))}
    data = {
        'palette': fam['palette'],
        'rows': fam['rows'],
        'families': [{'id': F['id'], 'row': F['row'], 'label': F['label'],
                      # Author and year shown before this one button, where
                      # its row has no title of its own to carry them.
                      'lead': F.get('lead'),
                      'name': F.get('plainName') or plain(F['name']),
                      'profile': F['id'] in profiles} for F in fam['families']],
        'edges': edge_fams,
        'values': values,
    }
    return ('/* Generated by make-pages.py from families.json and refs.json — '
            'do not edit by hand. */\n'
            'window.FAMILY_DATA = ' + json.dumps(data, ensure_ascii=False, indent=1) + ';\n')


def related_items(fam):
    """The variants from the literature, as (group, item) pairs in order."""
    return [(g, it) for g in (fam.get('related') or {}).get('groups', [])
            for it in g['items']]


KIND_WORD = {'paper': 'stated', 'direct': 'from the definition',
             'assembled': 'assembled here', 'derived': 'derived', 'open': 'not determined'}


class Numbering(dict):
    """Reference numbers handed out in order of first use on a page, so a
    page can be rendered first and its reference list built after."""
    def __missing__(self, key):
        self[key] = len(self) + 1
        return self[key]


def page_html(title, up, heading, subtitle, gloss, facts, numof, bib):
    """PAGE, with the References heading left out when the page cites nothing."""
    html = PAGE.format(title=title, mark=GEN_MARK, up=up, heading=heading, subtitle=sub_html(subtitle),
                       gloss=gloss, facts=facts, bibitems=bib_items(list(numof), numof, bib))
    if not numof:
        html = html.replace('  <h2>References</h2>\n  <ol class="refs">\n  </ol>\n', '')
    return html


class FamilyKit:
    """What the families overview and the page of each family share: how a
    value, its source and a separation are written. `up` is the path from the
    page to the site's root, for the links to measure and edge pages."""

    def __init__(self, fam, profiles, refs, edges, bib, numof, up=''):
        self.fam, self.profiles, self.refs, self.edges, self.bib = fam, profiles, refs, edges, bib
        self.numof, self.up = numof, up
        self.scale = fam['scale']
        self.top = len(self.scale) - 1

    def sym(self, n):
        return m(node_sym(n, self.refs))

    def chain(self, path):
        return m(' \\to '.join(node_sym(p, self.refs) for p in path))

    def node_link(self, n):
        return f'<a href="{self.up}nodes/{n}.html">{self.sym(n)}</a>'

    def seed_html(self, spec):
        how = f' <span class="fam-how">{mathify(spec["how"])}</span>' if spec.get('how') else ''
        if spec.get('cites'):
            return ' · '.join(cite_html(c, self.bib, self.numof[c['key']]) for c in spec['cites']) + how
        if spec.get('uses'):
            return ('<span class="fam-tag">Assembled here; no paper states it. From</span> '
                    + ' · '.join(cite_html(c, self.bib, self.numof[c['key']]) for c in spec['uses'])
                    + how)
        return '<span class="fam-tag">From the definition, not from a paper.</span>' + how

    def src_html(self, src, lower):
        if src is None:
            return '<span class="fam-none">—</span>'
        if src['type'] == 'trivial':
            return '<span class="fam-none">only \\(O(n)\\), which holds for every string</span>'
        path = src['path']
        if src['type'] == 'cap':
            claim = mathify(self.refs['edges'][src['edge']]['claim'])
            via = f', carried along {self.chain(path)}' if len(path) > 1 else ''
            return (f'From <a href="{self.up}edges/{src["edge"]}.html">{claim}</a> '
                    f'with \\(\\delta = \\Theta(1)\\){via}')
        if len(path) > 1:
            far = path[0] if lower else path[-1]
            return f'From {self.sym(far)}, along {self.chain(path)}'
        return self.seed_html(src['spec'])

    def refs_of(self, v):
        keys = []
        for s in (v['lsrc'] if v['lo'] > 0 else None, v['hsrc'] if v['hi'] < self.top else None):
            if s and s['type'] == 'seed' and len(s['path']) == 1:
                for c in s['spec'].get('cites', []):
                    if c['key'] not in keys:
                        keys.append(c['key'])
        return ''.join(f'<a href="#ref{self.numof[k]}">[{self.numof[k]}]</a>' for k in keys)

    def rel(self, e, small, big):
        return (f'<a href="{self.up}edges/{e["id"]}.html">'
                f'{m(node_sym(small, self.refs) + " = o(" + node_sym(big, self.refs) + ")")}</a>')

    def swatch(self, F):
        row = {r['id']: r for r in self.fam['rows']}[F['row']]
        return (f'<span class="fk-swatch" style="border-top-color:'
                f'{self.fam["palette"][row["colour"]]["line"]}" aria-hidden="true"></span>')

    def sources_table(self, F, measures):
        """Every measure's growth on F, with the source of each of its bounds,
        and what is known beyond that where the bounds do not meet."""
        trs, loose = [], []
        for n in measures:
            v = self.profiles[F['id']][n]
            growth = rate_html(v, self.scale) or '<span class="fam-none">—</span>'
            if v['kind'] == 'open':
                src = '<td colspan="2"><span class="fam-none">nothing beyond \\(O(n)\\)</span></td>'
            else:
                parts = split_sources(v, self.top)
                if parts[0] == 'one':
                    src = f'<td colspan="2">{self.src_html(parts[1], v["lo"] == self.top)}</td>'
                else:
                    src = (f'<td>{self.src_html(parts[1], True)}</td>'
                           f'<td>{self.src_html(parts[2], False)}</td>')
            trs.append(f'      <tr id="v-{F["id"]}-{n}"><td>{self.node_link(n)}</td>'
                       f'<td class="fam-growth">{growth}</td>'
                       f'<td class="fam-kind fam-kind--{v["kind"]}">{KIND_WORD[v["kind"]]}</td>{src}</tr>')
            if v['lo'] != v['hi'] and F.get('notes', {}).get(n):
                loose.append(f'{self.sym(n)}: {mathify(F["notes"][n])}')
        note_html = ''
        if loose:
            note_html = ('  <p class="kind-desc fam-loose"><strong>Not pinned down.</strong> '
                         + ' '.join(loose) + '</p>\n')
        return ('  <div class="table-scroll">\n  <table class="bounds fam-sources">\n'
                f'    <caption class="sr-only">Growth of each measure on '
                f'{esc(F.get("plainName") or plain(F["name"]))}, with the source of each bound</caption>\n'
                '    <thead><tr><th>Measure</th><th>Growth</th><th>Kind</th>'
                '<th>Lower bound from</th><th>Upper bound from</th></tr></thead>\n'
                '    <tbody>\n' + '\n'.join(trs) + '\n    </tbody>\n  </table>\n  </div>\n' + note_html)


def kinds_legend(count, where):
    """The five kinds of entry, for the growth tables. `where` says where the
    arguments behind the second and third kinds are written out."""
    return (
        '  <ul class="fam-legend">\n'
        f'    <li>\\(\\boldsymbol{{\\Theta(\\log n)}}\\) <span class="fam-refs">[n]</span>: <em>stated</em> '
        f'for this family in the source cited{count("paper")}.</li>\n'
        f'    <li>\\(\\Theta(1)\\)<span class="fam-mark">†</span>: <em>from the definition</em>. Immediate '
        f'from how the family is built, by the argument given {where}; not taken from '
        f'a paper{count("direct")}.</li>\n'
        f'    <li>\\(\\Theta(\\log n)\\)<span class="fam-mark">†</span>: <em>assembled here</em>. No paper '
        f'states it for this family; {where} gives the argument, which combines results '
        f'that the sources cited there do prove{count("assembled")}.</li>\n'
        f'    <li>\\(\\Theta(\\log n)\\), plain: <em>derived</em>. It follows from the entries of the first '
        'three kinds by relations that hold for every string: the solid arrows of the figure, where '
        '\\(X \\to Y\\) means \\(X = O(Y)\\), so that an upper bound travels back along an arrow and '
        'a lower bound forward; the derived upper bounds, evaluated where \\(\\delta = \\Theta(1)\\); '
        f'and \\(O(n)\\), which bounds every measure{count("derived")}.</li>\n'
        f'    <li><span class="fam-none">—</span>: <em>not determined</em> by any of the above'
        f'{count("open")}. This records what these pages can derive. It is not a claim that the '
        'question is open; what else is known is noted on the page of each family.</li>\n'
        '  </ul>\n')


def build_families_page(fam, profiles, rows, refs, edges, measures, bib):
    """families.html: how each measure grows on every family, what each family
    separates, and the variants from the literature that are not drawn."""
    numof = Numbering()
    kit = FamilyKit(fam, profiles, refs, edges, bib, numof)
    row_of = {r['id']: r for r in fam['rows']}
    by_fam = {}
    for e, i, fid, small, big in rows:
        by_fam.setdefault(fid, []).append((e, small, big))
    prof_fams = [F for F in fam['families'] if F['id'] in profiles]

    # The summary: one row per measure, one column per family with values.
    head = ''.join(f'<th><a href="{FAMILIES_SUBDIR}/{F["id"]}.html">{mathify(F["name"])}</a></th>'
                   for F in prof_fams)
    body = []
    for n in measures:
        cells = []
        for F in prof_fams:
            v = profiles[F['id']][n]
            note = esc(rate_note(v, kit.scale, refs, edges, bib,
                                 F.get('notes', {}).get(n))).replace('"', '&quot;')
            if v['kind'] == 'open':
                cell = '<span class="fam-none">—</span>'
            elif v['kind'] == 'paper':
                cell = f'{rate_html(v, kit.scale, bold=True)} <span class="fam-refs">{kit.refs_of(v)}</span>'
            elif v['kind'] in ('direct', 'assembled'):
                cell = f'{rate_html(v, kit.scale)}<span class="fam-mark">†</span>'
            else:
                cell = rate_html(v, kit.scale)
            cells.append(f'<td class="fam-cell fam-cell--{v["kind"]}" title="{note}">{cell}</td>')
        body.append(f'      <tr><td>{kit.node_link(n)}</td>{"".join(cells)}</tr>')

    fam_rows, last_row = [], None
    for F in fam['families']:
        row = row_of[F['row']]
        if row.get('title') and row['id'] != last_row:
            fam_rows.append('      <tr class="fam-group"><th colspan="3" scope="colgroup">'
                            f'{kit.swatch(F)} {esc(row["title"])}</th></tr>')
        last_row = row['id']
        seps = ', '.join(kit.rel(*x) for x in by_fam.get(F['id'], []))
        lead = '' if row.get('title') else kit.swatch(F) + ' '
        fam_rows.append(f'      <tr id="family-{F["id"]}"><td>{lead}'
                        f'<a href="{FAMILIES_SUBDIR}/{F["id"]}.html">{mathify(F["name"])}</a></td>'
                        f'<td>{mathify(F["define"])}</td><td>{seps}</td></tr>')

    # Variants from the literature: named and sourced, but not drawn.
    var_rows, last_group = [], None
    for g, it in related_items(fam):
        if g['id'] != last_group:
            var_rows.append('      <tr class="fam-group"><th colspan="3" scope="colgroup">'
                            f'{esc(g["title"])}</th></tr>')
            last_group = g['id']
        cites = ' · '.join(cite_html(c, bib, numof[c['key']]) for c in it.get('cites', []))
        var_rows.append(
            f'      <tr id="variant-{it["id"]}"><td><span class="fam-vname">{mathify(it["name"])}</span>'
            f'<span class="fam-how">{mathify(it["define"])}</span></td>'
            f'<td>{mathify(it["shows"])}<span class="fam-how">{cites}</span></td>'
            f'<td>{prose_links(it["why"])}</td></tr>')
    variants_html = ''
    if var_rows:
        variants_html = (
            '  <h2 id="family-variants">Variants in the literature</h2>\n'
            '  <p class="kind-desc">Other families that the sources consulted for these pages build '
            'on the same words. The figure itself uses four such families: the odd and the even '
            'Fibonacci words, the Thue–Morse words and the strings of Bille et al. (2018). None of '
            'the families below is drawn, and the last column says why: most show how far one '
            'measure can move under an operation (reversing the string, editing one character, '
            'changing the alphabet order, applying a morphism) and do not separate two measures. '
            'The list is not a complete survey.</p>\n'
            '  <p class="kind-desc fam-next">Each row keeps the notation of its source, and two conventions '
            'differ from the figure\'s. Several papers index the Fibonacci words from '
            '\\(F_0 = b\\), \\(F_1 = a\\), written \\(s_0\\), \\(s_1\\) by Giuliani et al.; their word of '
            'order \\(i\\) is \\(F_{i+1}\\) in the figure, so odd and even are exchanged. And several '
            'take the BWT of the string itself: in the rows that say so, \\(r\\) is the number of '
            'runs without an end marker and \\(r_\\$\\) the number with one, which is the figure\'s '
            '\\(r\\).</p>\n'
            '  <div class="table-scroll">\n  <table class="bounds fam-variants">\n'
            '    <caption class="sr-only">Families from the literature built on Fibonacci words, '
            'the Thue–Morse sequence or the period-doubling sequence that are not in the figure</caption>\n'
            '    <thead><tr><th>Family</th><th>What its source shows</th>'
            '<th>Why it is not in the figure</th></tr></thead>\n'
            '    <tbody>\n' + '\n'.join(var_rows) + '\n    </tbody>\n  </table>\n  </div>\n')

    count_of = {k: sum(1 for F in prof_fams for v in profiles[F['id']].values() if v['kind'] == k)
                for k in KIND_WORD}
    facts = (
        '  <h2 id="family-values">Growth of each measure</h2>\n'
        f'  <p class="kind-desc">How each measure grows with the length \\(n\\) on the '
        f'{len(prof_fams)} families for which sources state values: \\(\\Theta\\) where the growth '
        'is known up to a constant factor, \\(O\\) or \\(\\Omega\\) where only one side is. Hover '
        'an entry for where it comes from; each family\'s name leads to its page, which gives the '
        'source of every bound. Every entry is of one of five kinds.</p>\n'
        + kinds_legend(lambda k: f' ({count_of[k]} entries)' if k == 'paper' else f' ({count_of[k]})',
                       'on the page of the family') +
        '  <div class="table-scroll">\n  <table class="bounds fam-table">\n'
        '    <caption class="sr-only">Growth of each measure on the families with stated values</caption>\n'
        f'    <thead><tr><th>Measure</th>{head}</tr></thead>\n'
        '    <tbody>\n' + '\n'.join(body) + '\n    </tbody>\n  </table>\n  </div>\n'
        '  <h2 id="family-list">Every family</h2>\n'
        '  <p class="kind-desc">The line beside each name is its color in the figure. Families '
        'under one heading share a row of the key there, which names the paper that proves their '
        'separations.</p>\n'
        '  <div class="table-scroll">\n  <table class="bounds">\n'
        '    <caption class="sr-only">Every separating family and what it separates</caption>\n'
        '    <thead><tr><th>Family</th><th>Definition</th><th>Separates</th></tr></thead>\n'
        '    <tbody>\n' + '\n'.join(fam_rows) + '\n    </tbody>\n  </table>\n  </div>\n'
        + variants_html)
    index = ('  <p class="kind-desc">The string families behind the Separation rows of the detail '
             'pages, the same ones the figure can color its arrows by. The classical families go '
             'by their usual names; a family from a single paper goes by the symbol that paper '
             'writes for it. First <a href="#family-values">how each measure grows</a> on them, then '
             '<a href="#family-list">every family</a> with its definition and what it separates'
             + (', then <a href="#family-variants">variants from the literature</a> that are not '
                'drawn' if var_rows else '')
             + '. Each family also has a page of its own, with the source of every value. The '
             'claims themselves are <a href="claims.html">collected by kind</a>.</p>\n')
    heading = 'Separating families'
    subtitle = (f'{len(fam["families"])} families, each witnessing at least one separation in the '
                'figure.')
    return page_html(heading, '', heading, subtitle, index, facts, numof, bib)


def build_family_page(F, fam, profiles, rows, refs, edges, measures, bib):
    """families/<id>.html: one family's definition, what it separates, and
    every measure's growth on it with the source of each bound."""
    numof = Numbering()
    kit = FamilyKit(fam, profiles, refs, edges, bib, numof, up='../')
    row = {r['id']: r for r in fam['rows']}[F['row']]
    seps = [kit.rel(e, small, big) for e, i, fid, small, big in rows if fid == F['id']]
    facts = ('  <h2 id="definition">Definition</h2>\n'
             f'  <p>{mathify(F["define"])}</p>\n'
             '  <h2 id="separates">Separates</h2>\n'
             '  <p>' + (', '.join(seps) if seps else 'No arrow of the figure.') + '</p>\n')
    if F['id'] in profiles:
        count_of = {k: sum(1 for v in profiles[F['id']].values() if v['kind'] == k)
                    for k in KIND_WORD}
        facts += ('  <h2 id="values">Growth of each measure</h2>\n'
                  '  <p class="kind-desc">How each measure grows with the length \\(n\\) on this '
                  'family, and where each bound comes from. A chain such as '
                  '\\(\\delta \\to \\gamma \\to s\\) runs along solid arrows of the figure, from the '
                  'smaller measure to the larger. Where one source accounts for both bounds, it spans '
                  'both columns. The Kind column says which of five kinds each entry is: '
                  + '; '.join(f'<em>{KIND_WORD[k]}</em> ({count_of[k]})' for k in KIND_WORD
                              if count_of[k])
                  + f'. They are explained on <a href="../{FAMILIES_PAGE}#family-values">the '
                  'overview of the families</a>.</p>\n'
                  + kit.sources_table(F, measures))
    who = f'{esc(row["title"])} · ' if row.get('title') else ''
    subtitle = (f'{kit.swatch(F)} {who}One of the <a href="../{FAMILIES_PAGE}">separating '
                'families</a> of the figure.')
    return page_html(esc(F.get('plainName') or plain(F['name'])), '../', mathify(F['name']),
                     subtitle, '', facts, numof, bib)


RELATIONS = ('O', 'Theta', 'separation', 'incomparable')
COMPLEXITY = ('linear_time', 'np_hard')
GRAPH_JS = 'graph.js'


def load_graph(refs, problems):
    """The graph refs.json describes: node ids in its order, the edges as
    {'id', 'from', 'to', 'relation'} in its order, and the derived upper
    bounds. Anything malformed is added to `problems`."""
    nodes = list(refs['nodes'])
    derived = {n for n, it in refs['nodes'].items() if it.get('derived')}
    edges, pairs = [], set()
    for eid, it in refs['edges'].items():
        frm, to, rel = it.get('from'), it.get('to'), it.get('relation')
        if frm not in refs['nodes'] or to not in refs['nodes']:
            problems.append(f'edge {eid}: `from` and `to` must name nodes in refs.json')
            continue
        if eid != f'{frm}-{to}':
            problems.append(f'edge {eid}: its id must be {frm}-{to}, from its ends')
        if rel not in RELATIONS:
            problems.append(f'edge {eid}: `relation` must be one of {", ".join(RELATIONS)}')
        if frozenset((frm, to)) in pairs:
            problems.append(f'edge {eid}: a second edge between the same two nodes')
        pairs.add(frozenset((frm, to)))
        edges.append({'id': eid, 'from': frm, 'to': to, 'relation': rel})
    return nodes, edges, derived


def complexity_of(it, nid, problems):
    """The `complexity` of a node's compute row, or None if it has none."""
    rows = [f for f in it['facts'] if f['kind'] == 'compute']
    if len(rows) > 1:
        problems.append(f'node {nid}: more than one compute row')
    for f in rows:
        if f.get('complexity') not in COMPLEXITY:
            problems.append(f'node {nid}: its compute row needs `complexity`, '
                            f'one of {", ".join(COMPLEXITY)}')
    return rows[0].get('complexity') if rows else None


def build_graph_js(refs, nodes, edges, derived, fstat, problems):
    """graph.js: what the figure shows, for app.js to draw. `symbol` is the
    measure's symbol in plain text, as its tooltips name it; `shade` is the
    one figure_status derives."""
    data = {
        'nodes': {n: {'symbol': tip(refs['nodes'][n]['claim'].split('—')[0].strip()),
                      'derived': n in derived,
                      'complexity': complexity_of(refs['nodes'][n], n, problems),
                      'shade': fstat[n]['shade']}
                  for n in nodes},
        'edges': {e['id']: {'from': e['from'], 'to': e['to'], 'relation': e['relation']}
                  for e in edges},
    }
    return ('/* Generated by make-pages.py from refs.json — do not edit by hand. */\n'
            'window.GRAPH_DATA = ' + json.dumps(data, ensure_ascii=False, indent=1) + ';\n')


def layout_problems(nodes, edges):
    """app.js draws a node or edge only if it has a layout entry: report ids
    refs.json has that app.js does not lay out, and the other way round."""
    src = open(os.path.join(HERE, 'app.js'), encoding='utf-8').read()
    out = []
    for name, ids in (('NODE_LAYOUT', nodes), ('EDGE_LAYOUT', [e['id'] for e in edges])):
        block = re.search(r'const ' + name + r' = \[([\s\S]*?)\n\];', src)
        if not block:
            return [f'app.js: no {name} list']
        laid = re.findall(r"\{\s*id: '([^']+)'", block.group(1))
        for x in sorted(set(ids) - set(laid)):
            out.append(f'app.js: {x} is in refs.json but has no entry in {name}, so it is not drawn')
        for x in sorted(set(laid) - set(ids)):
            out.append(f'app.js: {name} lays out {x}, which refs.json does not have')
        for x in sorted({x for x in laid if laid.count(x) > 1}):
            out.append(f'app.js: {x} is laid out twice in {name}')
    return out


STATUS_PROPS = ('reachable', 'access', 'search')
STATUS_VALUES = ('yes', 'announced', 'impossible', 'open')
# The figure's four shades, by the class app.js draws each with, as the
# legend names them.
SHADE_WORD = {'full': 'Dark gray', 'indexed': 'Hatched', 'reachable': 'Gray', 'unreachable': 'White'}


# What a row's `status` can give, and the values each can take.
EDGE_STATUS = {'bound': ('open',), 'separation': ('open', 'impossible')}


def check_status_rows(refs, problems):
    """A row's `status` gives, for a node, its reachability, access or search
    (`yes`, `announced`, `impossible` or `open`). For an edge, an open row
    can say its bound is open, and a no-separation row says whether a
    separation is open (no family known) or impossible (the two are within
    a constant factor). Every reachability, access, search and no-separation
    row carries one."""
    for grp in ('nodes', 'edges'):
        for iid, it in refs[grp].items():
            seps = any(f['kind'] == 'separation' for f in it['facts'])
            for i, f in enumerate(it['facts']):
                st, where = f.get('status'), f'{grp[:-1]} {iid}#{i}'
                if st is None:
                    if (grp == 'nodes' and f['kind'] in STATUS_PROPS) or f['kind'] == 'none':
                        problems.append(f'{where}: a "{KIND_LABEL[f["kind"]]}" row needs `status`')
                    continue
                if grp == 'edges':
                    for k, v in st.items():
                        if v not in EDGE_STATUS.get(k, ()):
                            problems.append(f'{where}: `status` cannot give {k} as {v!r}')
                    if f['kind'] == 'open' and set(st) != {'bound'}:
                        problems.append(f'{where}: an open row on an edge can only say its bound is open')
                    elif f['kind'] == 'none' and set(st) != {'separation'}:
                        problems.append(f'{where}: a no-separation row gives `separation`, and only that')
                    elif f['kind'] not in ('open', 'none'):
                        problems.append(f'{where}: only open and no-separation rows on an edge carry `status`')
                    sep = st.get('separation')
                    rel = it.get('relation')
                    if sep == 'impossible' and rel != 'Theta':
                        problems.append(f'{where}: says no separation can exist, which holds only '
                                        f'for a Theta edge')
                    if sep == 'open' and rel != 'O':
                        problems.append(f'{where}: an open separation belongs on an O edge')
                    if sep and seps:
                        problems.append(f'{where}: says there is no separation, but the edge has a separation row')
                    continue
                if f['kind'] not in STATUS_PROPS + ('open',):
                    problems.append(f'{where}: only reachability, access, search and open '
                                    f'rows carry `status`')
                for k, v in st.items():
                    if k not in STATUS_PROPS:
                        problems.append(f'{where}: `status` gives {k!r}; it can give '
                                        f'{", ".join(STATUS_PROPS)}')
                    if v not in STATUS_VALUES:
                        problems.append(f'{where}: `status` value {v!r} is not allowed')
                    if f['kind'] == 'open' and v != 'open':
                        problems.append(f'{where}: an open row can only say `open`')
                if f['kind'] in STATUS_PROPS and st.get(f['kind']) in (None, 'open'):
                    problems.append(f'{where}: its `status` must give {f["kind"]}, and not as open')


def bound_established(it):
    """Whether an edge's bound holds for the figure's measures: a row proves
    or derives it, and no row says it is open."""
    kinds = {f['kind'] for f in it['facts']}
    return (bool(kinds & {'bound', 'derived'})
            and not any((f.get('status') or {}).get('bound') == 'open' for f in it['facts']))


def figure_status(refs, nodes, edges, problems):
    """Each node's reachability, access and indexed search, and its shade.

    Returns {node: {'status': {prop: value}, 'shade': key or None}}. A value
    is {'value', 'how', ...}: stated by a row of the node's page (how
    'stated', with the row), or derived by one of two rules, in as few steps
    as possible:
      'own'   reachable, from access or indexed search in O(X) space: either
              structure encodes the string in that space; and so, the other
              way, access and search are impossible in O(X) space when X is
              not reachable;
      'edge'  carried along an edge X -> Y whose bound X = O(Y) is
              established, or along X = Theta(Y) either way: what X
              supports in O(X) space fits in O(Y). Only `yes` and
              `announced` carry; that X is not reachable says nothing of Y.
    A stated `open` or `impossible` that the rules contradict is a problem,
    as is a node the figure has no shade for.
    """
    carriers = {n: [] for n in nodes}   # node -> [(edge, the node it carries from)]
    for e in edges:
        if e['relation'] not in ('O', 'Theta'):
            continue
        it = refs['edges'][e['id']]
        if bound_established(it):
            carriers[e['to']].append((e, e['from']))
            if e['relation'] == 'Theta':
                carriers[e['from']].append((e, e['to']))
        elif not any((f.get('status') or {}).get('bound') == 'open' for f in it['facts']):
            problems.append(f'edge {e["id"]}: no row establishes its bound, and none says it is open')

    val = {n: {} for n in nodes}
    for n in nodes:
        for i, f in enumerate(refs['nodes'][n]['facts']):
            for p, v in (f.get('status') or {}).items():
                if p not in STATUS_PROPS:
                    continue
                if p in val[n] and val[n][p]['value'] != v:
                    problems.append(f'node {n}: rows #{val[n][p]["row"]} and #{i} disagree on {p}')
                    continue
                val[n].setdefault(p, {'value': v, 'how': 'stated', 'row': i, 'kind': f['kind']})

    def candidates(n, p):
        out = []
        if p == 'reachable':
            for q in ('access', 'search'):
                if val[n].get(q, {}).get('value') == 'yes':
                    out.append({'value': 'yes', 'how': 'own', 'via': q})
        elif val[n].get('reachable', {}).get('value') == 'impossible':
            out.append({'value': 'impossible', 'how': 'own', 'via': 'reachable'})
        for e, src in carriers[n]:
            v = val[src].get(p)
            if v and v['value'] in ('yes', 'announced'):
                out.append({'value': v['value'], 'how': 'edge', 'edge': e, 'source': src,
                            'source_how': v['how']})
        # yes before announced, a node's own evidence before another's, a
        # stated source before a derived one; otherwise the edges' order. (An
        # impossible and a yes together are a contradiction, reported below.)
        return sorted(out, key=lambda c: (c['value'] != 'yes', c['how'] != 'own',
                                          c.get('source_how') != 'stated'))

    while True:   # one step of the rules per round, so each chain is shortest
        new = {}
        for n in nodes:
            for p in STATUS_PROPS:
                if p not in val[n]:
                    c = candidates(n, p)
                    if c:
                        new[(n, p)] = c[0]
        if not new:
            break
        for (n, p), c in new.items():
            val[n][p] = c

    out = {}
    for n in nodes:
        for p, v in val[n].items():
            if v['how'] == 'stated' and v['value'] in ('open', 'impossible'):
                c = [x for x in candidates(n, p) if x['value'] == 'yes']
                if c:
                    why = (f'its own {c[0]["via"]}' if c[0]['how'] == 'own'
                           else f'{c[0]["source"]} along {c[0]["edge"]["id"]}')
                    problems.append(f'node {n}#{v["row"]}: says {p} is {v["value"]}, '
                                    f'but it follows from {why}')
        r_, a_, s_ = (val[n].get(p, {}).get('value') for p in STATUS_PROPS)
        shade = ('unreachable' if r_ == 'impossible'
                 else 'full' if a_ == 'yes' and s_ == 'yes'
                 else 'indexed' if s_ == 'yes'
                 else None if a_ == 'yes'
                 else 'reachable' if r_ in ('yes', 'announced') else None)
        if shade is None:
            problems.append(f'node {n}: the figure has no shade for it'
                            + (': access without indexed search' if a_ == 'yes'
                               else ': nothing says whether it is reachable'))
        out[n] = {'status': val[n], 'shade': shade}
    return out


def status_rows(n, refs, fs):
    """What the figure's shade for a measure rests on, where no row of
    refs.json states it: rows for its page, each saying what it follows from.

    Returns {'shade', 'own', 'extra'}. `own` is the reachability row of a
    measure that is reachable because its access structure or index encodes
    the string. `extra` are the rows carried along an edge from another
    measure. A value that is impossible because the measure is not reachable
    gets no row: the reachability row says it.
    """
    sym_of = lambda x: refs['nodes'][x]['claim'].split('—')[0].strip().replace('$', '')
    X, st = sym_of(n), fs['status']
    space = f'$O({X})$'
    names = {'reachable': 'reachable', 'access': 'efficient access', 'search': 'indexed search'}
    own, carried = None, []
    for p in STATUS_PROPS:
        v = st.get(p)
        if not v or v['how'] == 'stated' or v['value'] == 'impossible':
            continue
        if v['how'] == 'own':
            what = {'access': 'the access structure', 'search': 'the index'}[v['via']]
            stated_by = (st.get(v['via']) or {}).get('kind', v['via'])
            own = {'kind': 'reachable', 'follows': f'the <em>{KIND_LABEL[stated_by]}</em> row',
                   'text': f'Reachable: {what} takes {space} space and encodes the string.'}
            continue
        e, src = v['edge'], v['source']
        for d in carried:
            if d['src'] == src and d['edge'] is e:
                d['props'].append(p)
                break
        else:
            carried.append({'src': src, 'edge': e, 'props': [p]})
    extra = []
    for d in carried:
        e = d['edge']
        a, b = sym_of(e['from']), sym_of(e['to'])
        rel = f'{a} = O({b})' if e['relation'] == 'O' else f'{a} = \\Theta({b})'
        labels = [KIND_LABEL[p] for p in d['props']]
        what = ' and '.join(names[p] for p in d['props'])
        extra.append({'kind': d['props'][0],
                      'label': ', '.join([labels[0]] + [x.lower() for x in labels[1:]]),
                      'text': f'Yes, {what} within {space} space: '
                              f'[${sym_of(d["src"])}$](nodes/{d["src"]}.html) has it, and ${rel}$.',
                      'follows': f'<a href="../edges/{e["id"]}.html">the edge</a>'})
    return {'shade': fs['shade'], 'own': own, 'extra': extra}


def place_status_rows(facts, own, extra):
    """The page's rows with the generated status rows among them: `own`
    before the first status row, `extra` after the last one (after the
    Introduced-by row where the page has no status row of its own)."""
    is_status = lambda f: f['kind'] in STATUS_PROPS or bool(f.get('status'))
    idx = [j for j, f in enumerate(facts) if is_status(f)]
    extra = list(extra)
    if own and not idx:
        extra.insert(0, own)
        own = None
    last = idx[-1] if idx else max((j for j, f in enumerate(facts)
                                    if f['kind'] in ('definition', 'introduced')), default=-1)
    out = [] if last >= 0 else list(extra)
    for j, f in enumerate(facts):
        if own and idx and j == idx[0]:
            out.append(own)
        out.append(f)
        if j == last:
            out += extra
    return out


def spoken(tex):
    """A measure's symbol as a screen reader should say it: \\delta reads delta,
    z_{end} reads z sub end."""
    t = re.sub(r'\\([A-Za-z]+)', r'\1', tex.replace('$', ''))
    t = re.sub(r'_\{?([A-Za-z0-9]+)\}?', r' sub \1', t)
    return re.sub(r'\s+', ' ', t).strip()


def and_list(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


# Papers with a version of the figure of their own, by bib.json key. index.html
# links them under the figure as [1], [2], … to their DOIs.
RELATED_FIGURES = ('knp23', 'navUrbina25', 'fujimaru26')


def build_index(refs, nodes, edges, derived, fstat, order, problems, bib):
    """index.html, with the parts that depend on the data rewritten: the
    legend's exceptions to the promise that a solid arrow between two
    measures has a separating family, the figure's accessible description,
    and the citations of the papers with a version of the figure. The rest of
    the file is written by hand and kept as it is."""
    path = os.path.join(HERE, 'index.html')
    html = open(path, encoding='utf-8').read()
    sym = lambda n: refs['nodes'][n]['claim'].split('—')[0].strip().replace('$', '')

    # Solid arrows between measures with no separating family known.
    unknown = []
    for e in sorted(edges, key=lambda e: (order[e['from']], order[e['to']])):
        if e['relation'] != 'O' or e['from'] in derived or e['to'] in derived:
            continue
        if any((f.get('status') or {}).get('separation') == 'open'
               for f in refs['edges'][e['id']]['facts']):
            unknown.append(m(f'{sym(e["from"])} \\to {sym(e["to"])}'))
    sentence = ('Solid arrows between two measures have such a family too'
                + (f', except {and_list(unknown)}.' if unknown else '.'))
    new, k = re.subn(r'(<!-- generated: legend-exceptions -->)[\s\S]*?(<!-- /generated -->)',
                     lambda mt: mt.group(1) + sentence + mt.group(2), html)
    if k != 1:
        problems.append('index.html: needs one <!-- generated: legend-exceptions --> … '
                        '<!-- /generated --> span')
    html = new

    # The papers with a version of the figure: numbered links to their DOIs,
    # each with its citation as the link's title.
    links = []
    for i, key in enumerate(RELATED_FIGURES, 1):
        b = bib.get(key)
        if not b or not b.get('doi'):
            problems.append(f'index.html: RELATED_FIGURES needs {key!r} in bib.json, with a DOI')
            continue
        cite = f'{b["authors"]}. {b["title"]}. {b["venue"]}, {b["year"]}.'
        links.append(f'<a href="https://doi.org/{b["doi"]}" '
                     f'title="{esc(cite).replace(chr(34), "&quot;")}">[{i}]</a>')
    new, k = re.subn(r'(<!-- generated: related-figures -->)[\s\S]*?(<!-- /generated -->)',
                     lambda mt: mt.group(1) + and_list(links) + mt.group(2), html)
    if k != 1:
        problems.append('index.html: needs one <!-- generated: related-figures --> … '
                        '<!-- /generated --> span')
    html = new

    # The figure's description: what it shows, and the shades that are not
    # what the legend alone would lead a reader to expect.
    n_meas = sum(1 for n in nodes if n not in derived)
    white = [spoken(sym(n)) for n in nodes if fstat[n]['shade'] == 'unreachable']
    announced = [spoken(sym(n)) for n in nodes
                 if fstat[n]['status'].get('reachable', {}).get('value') == 'announced']
    notes = []
    if white:
        notes.append(f'{and_list(white)} {"is" if len(white) == 1 else "are"} left white, '
                     f'being provably not reachable')
    if announced:
        notes.append(f'{and_list(announced)} {"is" if len(announced) == 1 else "are"} drawn gray: '
                     f'reachable, with the proof to be announced')
    desc = (f'Directed graph of {n_meas} repetitiveness measures and {len(derived)} derived upper '
            f'bounds. Solid arrows denote asymptotic upper bounds, dotted arrows denote known '
            f'separations, a double line denotes equality up to a constant factor, and a '
            f'double-headed dotted arrow denotes incomparability. Node shading encodes which '
            f'measures admit encoding, efficient access and indexed search'
            + ('; ' + ', and '.join(notes) if notes else '')
            + '. Every node and edge is a link to its own detail page.')
    new, k = re.subn(r'(<svg id="fig9"[^>]*?\saria-label=")[^"]*(")',
                     lambda mt: mt.group(1) + esc(desc).replace('"', '&quot;') + mt.group(2), html)
    if k != 1:
        problems.append('index.html: the figure, <svg id="fig9">, needs an aria-label')
    return new


# Every generated file is one of these top-level files or an .html file in one
# of these folders; nothing else in those folders is expected.
GENERATED_DIRS = ('nodes', 'edges', CLAIMS_SUBDIR, FAMILIES_SUBDIR)


def sync_outputs(outputs, check, prune):
    """Write the generated files, or with `check` compare them with the disk.

    `outputs` maps a path relative to HERE to the file's full text. Returns
    (missing, changed, orphans): files the data gives but the disk lacks,
    files whose text differs, and .html files in the generated folders that
    nothing generates. Without `check`, missing and changed files are
    written, so both lists come back as what was written."""
    missing, changed = [], []
    for rel in sorted(outputs):
        path = os.path.join(HERE, rel)
        data = outputs[rel].encode('utf-8')
        if not os.path.exists(path):
            missing.append(rel)
        else:
            with open(path, 'rb') as fh:
                if fh.read() == data:
                    continue
            changed.append(rel)
        if not check:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as fh:
                fh.write(data)
    on_disk = {os.path.relpath(x, HERE) for d in GENERATED_DIRS
               for x in glob.glob(os.path.join(HERE, d, '*.html'))}
    orphans = sorted(on_disk - set(outputs))
    if prune and not check:
        for o in orphans:
            os.remove(os.path.join(HERE, o))
    return missing, changed, orphans


def main():
    check = '--check' in sys.argv
    prune = '--prune' in sys.argv
    outputs = {}   # path relative to HERE -> full text of the generated file
    bib = json.load(open(os.path.join(HERE, 'bib.json'), encoding='utf-8'))
    refs = json.load(open(os.path.join(HERE, 'refs.json'), encoding='utf-8'))
    problems = []
    nodes, edges, derived = load_graph(refs, problems)
    order = {n: i for i, n in enumerate(nodes)}
    problems += layout_problems(nodes, edges)
    check_status_rows(refs, problems)
    fstat = figure_status(refs, nodes, edges, problems)

    # The legend promises that a solid arrow between two measures is strict:
    # its page must give a separating family, or say that none is known.
    # Edges that touch a derived upper bound are exempt; for those the useful
    # question is whether the bound is tight, recorded as a `tight` row where
    # it is known.
    for e in edges:
        if e['relation'] != 'O' or e['from'] in derived or e['to'] in derived:
            continue
        kinds = {f['kind'] for f in refs['edges'].get(e['id'], {}).get('facts', [])}
        if not kinds & {'separation', 'none'}:
            problems.append(f'edge {e["id"]}: solid edge between measures '
                            f'with neither a separation nor a "none" row')

    # Result-level coverage: a citation without `where` names a paper but not the
    # theorem or lemma inside it. Listed so the remaining work is enumerable
    # rather than invisible; --where prints the individual sites.
    vague, unresolved, total_cites = [], [], 0
    for kindname in ('nodes', 'edges'):
        for iid, it in refs[kindname].items():
            for i, f in enumerate(it['facts']):
                if f.get('unresolved'):
                    unresolved.append(f'{kindname}/{iid}#{i}')
                for c in f.get('cites', []):
                    total_cites += 1
                    if not c.get('where'):
                        vague.append(f'{kindname}/{iid}#{i} {c["key"]}')

    # The rows of a detail page: a measure's definition comes first, its
    # sensitivity rows in a fixed order, and a row's table and `here` are
    # well formed.
    for grp in ('nodes', 'edges'):
        for iid, it in refs[grp].items():
            where = f'{grp[:-1]} {iid}'
            kinds = [f['kind'] for f in it['facts']]
            if grp == 'nodes' and iid in nodes:
                n_def = kinds.count('definition')
                if iid in derived and n_def:
                    problems.append(f'{where}: a derived upper bound has a gloss, not a definition row')
                elif iid not in derived and (n_def != 1 or kinds[0] != 'definition'):
                    problems.append(f'{where}: a measure\'s page starts with its one definition row')
                if iid not in derived and it.get('gloss'):
                    problems.append(f'{where}: a measure has a definition row; its `gloss` is not shown')
            elif 'definition' in kinds:
                problems.append(f'{where}: only a measure has a definition row')
            sens = [SENSITIVITY_ORDER.index(k) for k in kinds if k in SENSITIVITY_ORDER]
            if sens != sorted(sens):
                problems.append(f'{where}: sensitivity rows go edits, reversal, other operations')
            for i, f in enumerate(it['facts']):
                if 'text' not in f:
                    problems.append(f'{where}#{i}: a row needs `text` (it may be empty beside a table)')
                    f['text'] = ''
                if f.get('here') not in (None, True) and not isinstance(f['here'], str):
                    problems.append(f'{where}#{i}: `here` is true or the part of the row made here')
                tb = f.get('table')
                if tb is None:
                    if not f['text']:
                        problems.append(f'{where}#{i}: a row with no table needs text')
                    continue
                cols = tb.get('cols')
                ok = (isinstance(tb.get('rows'), list) and tb['rows']
                      and all(isinstance(r, list) and len(r) == 2 and isinstance(r[1], list)
                              and len(r[1]) in ({1, len(cols)} if cols else {1}) for r in tb['rows']))
                if not ok:
                    problems.append(f'{where}#{i}: `table` needs rows of a label and its cells, one cell '
                                    f'or one for each of `cols`')
                    del f['table']

    written = 0
    for nid in nodes:
        if nid not in refs['nodes']:
            continue
        it = refs['nodes'][nid]
        sym = it['claim'].split('—')[0].strip()
        rest = it['claim'].split('—', 1)[1].strip() if '—' in it['claim'] else ''
        # A derived upper bound is a formula, not a measure: its heading says so.
        if it.get('derived'):
            rest = f'{rest} (derived upper bound)' if rest else 'derived upper bound'
        html = build(it, 'node', bib,
                     heading=m(sym) + (f' — {mathify(rest)}' if rest else ''),
                     subtitle=mathify(it['gloss']) if it.get('derived') and it.get('gloss') else '',
                     iid=nid,
                     status=status_rows(nid, refs, fstat[nid]) if fstat[nid]['shade'] else None)
        outputs[f'nodes/{nid}.html'] = html
        written += 1

    for e in edges:
        if e['id'] not in refs['edges']:
            continue
        it = refs['edges'][e['id']]
        word, math = edge_math(e, refs)
        head = f'The {word} {math}'
        html = build(it, 'edge', bib,
                     heading=head,
                     subtitle=mathify(it['claim']) + '.', iid=e['id'])
        outputs[f'edges/{e["id"]}.html'] = html
        written += 1

    # Separating families: every separation row names one, the families'
    # values are carried along the solid arrows, and a row that its own
    # family's values contradict is reported.
    fam = json.load(open(os.path.join(HERE, 'families.json'), encoding='utf-8'))
    fam_ids = {F['id'] for F in fam['families']}
    # A row of the key is one colour: its families must be listed together.
    key_rows = {r['id']: r for r in fam['rows']}
    for r in fam['rows']:
        if r['colour'] not in fam['palette']:
            problems.append(f'families.json: row {r["id"]!r} has unknown colour {r["colour"]!r}')
    seen_rows, prev = set(), None
    for F in fam['families']:
        if F.get('row') not in key_rows:
            problems.append(f'families.json: family {F["id"]!r} is in no row of the key')
        elif F['row'] != prev and F['row'] in seen_rows:
            problems.append(f'families.json: the families of row {F["row"]!r} are not listed together')
        seen_rows.add(F.get('row'))
        prev = F.get('row')
        for n in F.get('notes', {}):
            if n not in nodes or n in derived:
                problems.append(f'family {F["id"]}: note for unknown measure {n}')
    # The variants table: sources must be in the bibliography, ids unique,
    # and every link must lead to a page that exists.
    seen_variants = set()
    for g, it in related_items(fam):
        if it['id'] in seen_variants or it['id'] in fam_ids:
            problems.append(f'families.json: variant id {it["id"]!r} is used twice')
        seen_variants.add(it['id'])
        for field in ('name', 'define', 'shows', 'why'):
            if not it.get(field):
                problems.append(f'families.json: variant {it["id"]!r} has no `{field}`')
        if not it.get('cites'):
            problems.append(f'families.json: variant {it["id"]!r} cites no source')
        for c in it.get('cites', []):
            if c['key'] not in bib:
                problems.append(f'families.json: variant {it["id"]!r} cites unknown {c["key"]!r}')
        for kind_, name_ in re.findall(r'\]\((nodes|edges)/([\w-]+)\.html\)', it.get('why', '')):
            known = nodes if kind_ == 'nodes' else {e_['id'] for e_ in edges}
            if name_ not in known:
                problems.append(f'families.json: variant {it["id"]!r} links to missing '
                                f'{kind_}/{name_}.html')
    # Every link in a claim goes to a page that exists.
    pages = {'nodes': set(nodes), 'edges': {e_['id'] for e_ in edges}, 'families': fam_ids}
    for grp in ('nodes', 'edges'):
        for iid, it in refs[grp].items():
            for i, f in enumerate(it['facts']):
                for mt in LINK_RE.finditer(f['text']):
                    if mt.group(4) not in pages[mt.group(3)]:
                        problems.append(f'{grp[:-1]} {iid}#{i}: links to missing {mt.group(2)}')
    rows = family_rows(refs, edges)
    for eid, it in refs['edges'].items():
        e = next((x for x in edges if x['id'] == eid), None)
        for i, f in enumerate(it['facts']):
            if f['kind'] != 'separation':
                continue
            tags = f.get('family') or []
            tags = [tags] if isinstance(tags, str) else tags
            if not tags:
                problems.append(f'edge {eid}#{i}: separation row names no family')
            for tg in tags:
                if tg not in fam_ids:
                    problems.append(f'edge {eid}#{i}: unknown family {tg!r}')
                # The row names its family by a link to the family's page,
                # where its definition is; the row does not repeat it.
                elif f'(families/{tg}.html)' not in f['text']:
                    problems.append(f'edge {eid}#{i}: separation row does not link its '
                                    f'family\'s page, families/{tg}.html')
            if e and f.get('larger') not in (None, 'both', e['from'], e['to']):
                problems.append(f'edge {eid}#{i}: `larger` is not an end of the edge')
    profiles = family_profiles(fam, refs, nodes, edges, derived, bib, problems)
    # A separation row says small = o(big) on its family. Compare with the
    # family's own values: contradicted, reproduced, or left undecided.
    scale_ids = [s_['id'] for s_ in fam['scale']]
    reproduced, undecided = 0, []
    for e, i, fid, small, big in rows:
        p = profiles.get(fid)
        if not p or small not in p or big not in p:
            continue
        if p[small]['lo'] >= p[big]['hi']:
            problems.append(f'edge {e["id"]}#{i}: says {small} = o({big}) on {fid}, but that '
                            f'family\'s values give {small} at least {scale_ids[p[small]["lo"]]} '
                            f'and {big} at most {scale_ids[p[big]["hi"]]}')
        elif p[small]['hi'] < p[big]['lo']:
            reproduced += 1
        else:
            undecided.append(f'{e["id"]}#{i} ({small} = o({big}) on {fid})')
    measures = [n for n in nodes if n not in derived]
    outputs[GRAPH_JS] = build_graph_js(refs, nodes, edges, derived, fstat, problems)
    outputs['index.html'] = build_index(refs, nodes, edges, derived, fstat, order, problems, bib)
    outputs[FAMILIES_JS] = build_families_js(fam, profiles, rows, refs, edges, derived, bib)

    claims_html, kind_pages, n_claims, n_kinds, here_page, n_here = build_claims(
        refs, bib, nodes, edges, derived, order, [F['id'] for F in fam['families']])
    outputs[CLAIMS_PAGE] = claims_html
    outputs[f'{CLAIMS_SUBDIR}/{HERE_PAGE}.html'] = here_page
    if HERE_PAGE in kind_pages:
        problems.append(f'a kind of claim cannot be called {HERE_PAGE!r}: that page lists the claims made here')
    for k, html in kind_pages.items():
        outputs[f'{CLAIMS_SUBDIR}/{k}.html'] = html
    outputs[FAMILIES_PAGE] = build_families_page(fam, profiles, rows, refs, edges, measures, bib)
    for F in fam['families']:
        outputs[f'{FAMILIES_SUBDIR}/{F["id"]}.html'] = build_family_page(
            F, fam, profiles, rows, refs, edges, measures, bib)

    missing, changed, orphans = sync_outputs(outputs, check, prune)

    print(f'{written} detail page(s) ({len(nodes)} nodes + {len(edges)} edges)')
    print(f'{CLAIMS_PAGE} and {n_kinds + 1} page(s) in {CLAIMS_SUBDIR}/ '
          f'({n_claims} claims under {n_kinds} badges; {n_here} of them derived here, '
          f'listed on {CLAIMS_SUBDIR}/{HERE_PAGE}.html)')
    print(f'{FAMILIES_PAGE} and {len(fam["families"])} page(s) in {FAMILIES_SUBDIR}/')
    kinds = {}
    for prof in profiles.values():
        for v in prof.values():
            kinds[v['kind']] = kinds.get(v['kind'], 0) + 1
    print(f'{FAMILIES_JS} '
          f'({len(fam["families"])} families, {len(rows)} family-tagged separations, '
          f'{len(related_items(fam))} variants listed, '
          f'{len(profiles)} with values: {kinds.get("paper", 0)} stated, '
          f'{kinds.get("direct", 0)} from the definition, {kinds.get("assembled", 0)} assembled here, '
          f'{kinds.get("derived", 0)} derived, '
          f'{kinds.get("open", 0)} not determined)')
    print(f'separations on those families: {reproduced} reproduced by the values, '
          f'{len(undecided)} not decided by them')
    if undecided and '--where' in sys.argv:
        print('separations the values do not decide:\n  ' + '\n  '.join(undecided))
    hows = [v['how'] for x in fstat.values() for v in x['status'].values()]
    shades = [x['shade'] for x in fstat.values()]
    print(f'shading: of {3 * len(nodes)} properties (reachable, access, search of each node), '
          f'{hows.count("stated")} stated, {len(hows) - hows.count("stated")} derived, '
          f'{3 * len(nodes) - len(hows)} not recorded; '
          + ', '.join(f'{shades.count(k)} {SHADE_WORD[k].lower()}' for k in SHADE_WORD))
    pinned = total_cites - len(vague)
    print(f'result-level coverage: {pinned}/{total_cites} citations name a theorem, '
          f'lemma or section; {len(vague)} name only the paper')
    if unresolved:
        print(f'{len(unresolved)} fact(s) marked unresolved: {", ".join(unresolved)}')
    if '--where' in sys.argv:
        print('citations without a `where`:\n  ' + '\n  '.join(vague))
    # The outputs against the disk. With --check nothing is written, so any
    # difference means the pages on disk are not what the data gives.
    n_out = len(outputs)
    if check:
        if missing:
            print(f'{len(missing)} generated file(s) missing: {", ".join(missing)}')
        if changed:
            print(f'{len(changed)} generated file(s) differ from what the data gives: '
                  f'{", ".join(changed)}')
        if not missing and not changed:
            print(f'all {n_out} generated files match the data')
    else:
        done = missing + changed
        if not done:
            print(f'all {n_out} generated files were already up to date')
        else:
            print(f'{len(done)} of {n_out} generated files written'
                  + (f': {", ".join(done)}' if len(done) <= 12 else '')
                  + ('; the others were already up to date' if len(done) < n_out else ''))
    if orphans:
        if prune and not check:
            print(f'pruned {len(orphans)} orphan(s): {", ".join(orphans)}')
        else:
            print(f'{len(orphans)} orphan(s), generated files that nothing generates now: '
                  f'{", ".join(orphans)}  — re-run with --prune to delete')
    if problems:
        print('PROBLEMS:\n  ' + '\n  '.join(problems))

    # Status 1 when the data has a problem or a generated file was left over;
    # with --check, also when a generated file is missing or out of date.
    failed = bool(problems) or (bool(orphans) and not (prune and not check))
    if check:
        failed = failed or bool(missing) or bool(changed)
    if failed:
        print('FAILED' + (' (--check)' if check else ''))
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
