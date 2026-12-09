/* =====================================================================
 * Repetitiveness Measures
 *
 * Base: G. Navarro, "Indexing Highly Repetitive String Collections",
 *   arXiv:2004.02781, Figure 9 (p. 26).
 * Updated with:
 *   - Fujimaru, Navarro, Romana & Urbina, "Smallest Suffixient Sets",
 *     arXiv:2506.05638, Figure 1  -> the measure χ and its relations
 *   - Shibata & Bannai, "String Representation Based on Substring
 *     Equation Systems", arXiv:2604.04377 -> the measure s, s = Θ(b),
 *     and the reachability of χ
 *
 * The graph is described declaratively below.  Every node and every edge
 * gets a detail page automatically: nodes/<id>.html and edges/<from>-<to>.html.
 * Filling one in is purely a matter of editing that file — nothing here
 * has to change.  A `detail` field overrides the derived URL.
 *
 * Coordinate system: SVG user units, viewBox 0 0 1300 620.
 * Node positions follow the relative arrangement of the published
 * figures; vertical spacing has been increased and several label boxes
 * re-flowed so that nothing overlaps.
 * ===================================================================== */

/* ---------- shading categories (Figure 9 caption) ---------- */
/* The four shades. Which node gets which is in graph.js: make-pages.py
   derives it from the reachability, access and search rows of refs.json,
   and each node's page shows what it rests on. */
const SHADES = {
  // not reachable
  unreachable: { fill: '#ffffff', text: '#000000' },
  // reachable: every string can be encoded in O(X) space; announced counts
  reachable: { fill: '#c9c9c9', text: '#000000' },
  // indexed search in O(X) space, efficient access not known
  indexed:   { fill: 'url(#hatch)', text: '#000000' },
  // efficient access and indexed search in O(X) space
  full:      { fill: '#6e6e6e', text: '#ffffff' }
};

/* ---------- label helper -------------------------------------------
 * A label is an array of runs.  {t} upright, {v} italic variable,
 * {sub} subscript, {sup} superscript.  This keeps subscripts, Greek
 * letters and `log` typeset the way the paper sets them.
 * ------------------------------------------------------------------ */
const L = {
  v:   s => ({ v: s }),   // italic Latin variable
  k:   s => ({ k: s }),   // upright Greek, as the figure sets it — this is
                          // what keeps ν visually distinct from italic v
  t:   s => ({ t: s }),
  sub: s => ({ sub: s }),
  sup: s => ({ sup: s })
};

/* ---------- nodes ---------------------------------------------------
 * `compute: 'easy' | 'hard'` records whether the measure is computable in
 * linear time or NP-hard to compute; it is set only where refs.json has a
 * citation for it, so several nodes carry no badge. The box "Complexity"
 * above the figure shows these.
 *
 * `derived: true` marks a compound upper bound — a measure times a
 * polylog factor, rather than a compression scheme in its own right.
 * The box "Derived bounds" above the figure hides these together with
 * every edge incident to one.
 * ------------------------------------------------------------------- */
const NODE_LAYOUT = [
  /* Rows 110 apart: chi, r and δ log(n/δ) at y = 160; r_B, v, the Lempel-Ziv
     variants and e at 270; the main row at 380; ν and ℓ at 490.

     --- derived upper bounds ---
     The three with nothing above them in the order, δ log(n/δ) log δ,
     δ log²(n/δ) and γ log(n/γ), are stacked in one column right of
     δ log(n/δ), their left edges lined up at x = 930 so that the three
     arrows out of it end together. e stands at the foot of that column: on
     aⁿ⁻¹$ it is Θ(n) while every derived bound is polylogarithmic, so it is
     not drawn left of any of them. */
  { id: 'dloglog', cx: 1015, cy:  88, w: 170, h: 38,
    label: [L.k('δ'), L.t(' log('), L.v('n'), L.t('/'), L.k('δ'), L.t(') log '), L.k('δ')] },

  { id: 'dlog', cx: 830, cy: 160, w: 112, h: 38,
    label: [L.k('δ'), L.t(' log('), L.v('n'), L.t('/'), L.k('δ'), L.t(')')] },

  { id: 'dlog2', cx: 991, cy: 150, w: 122, h: 38,
    label: [L.k('δ'), L.t(' log'), L.sup('2'), L.t('('), L.v('n'), L.t('/'), L.k('δ'), L.t(')')] },

  { id: 'chi', cx: 375, cy: 160, w: 48, h: 38,
    label: [L.k('\u03c7')],
    speak: 'chi' },

  /* --- chi and r on the top row, r_B and v under them --- */
  /* r_B sits under chi, left of v: b -> r_B is a short diagonal, and
     r ⇢ r_B runs straight from r's left edge into r_B's top. */
  { id: 'rB', cx: 372, cy: 270, w: 52, h: 38,
    label: [L.v('r'), L.sub('B')],
    speak: 'r sub B' },

  { id: 'v', cx: 465, cy: 270, w: 48, h: 38,
    label: [L.v('v')] },

  { id: 'r', cx: 616, cy: 160, w: 48, h: 38,
    label: [L.v('r')] },

  { id: 'glog', cx: 986, cy: 210, w: 112, h: 38,
    label: [L.k('γ'), L.t(' log('), L.v('n'), L.t('/'), L.k('γ'), L.t(')')] },

  /* --- Lempel-Ziv variants, above the main row: z_no over the gap between
     z and g_rl, z_end over g_rl, z_e over g --- */
  { id: 'zno', cx: 605, cy: 270, w: 54, h: 38,
    label: [L.v('z'), L.sub('no')] },

  { id: 'zend', cx: 698, cy: 270, w: 64, h: 38,
    label: [L.v('z'), L.sub('end')] },

  { id: 'ze', cx: 810, cy: 270, w: 50, h: 38,
    label: [L.v('z'), L.sub('e')] },

  { id: 'e', cx: 986, cy: 270, w: 48, h: 38,
    label: [L.v('e')] },

  /* --- main row --- */
  { id: 'delta', cx:  44, cy: 380, w: 48, h: 38,
    label: [L.k('δ')] },

  { id: 'gamma', cx: 144, cy: 380, w: 48, h: 38,
    label: [L.k('γ')] },

  { id: 's', cx: 228, cy: 380, w: 48, h: 38,
    label: [L.v('s')],
    speak: 's' },

  { id: 'b', cx: 312, cy: 380, w: 48, h: 38,
    label: [L.v('b')] },

  { id: 'c', cx: 443, cy: 380, w: 48, h: 38,
    label: [L.v('c')] },

  { id: 'z', cx: 531, cy: 380, w: 48, h: 38,
    label: [L.v('z')] },

  { id: 'grl', cx: 702, cy: 380, w: 56, h: 38,
    label: [L.v('g'), L.sub('rl')] },

  { id: 'g', cx: 830, cy: 380, w: 48, h: 38,
    label: [L.v('g')],
    aria: 'View details for the node g, the size of the smallest context-free grammar generating the string' },

  { id: 'nHk', cx: 992, cy: 380, w: 132, h: 38,
    label: [L.v('n'), L.t(' '), L.v('H'), L.sub('k'), L.t(' / log '), L.v('n')] },

  { id: 'nlogs', cx: 1160, cy: 380, w: 118, h: 38,
    label: [L.v('n'), L.t(' / log'), L.sub('σ'), L.t(' '), L.v('n')] },

  /* --- bottom row. ν = O(ℓ) and ℓ = O(g) are the only bounds on ℓ, so any
     place between ν and g is true to the order; under z, the arrows into ℓ
     from r, g_rl and z_e come in from above, with no lanes under the
     figure. --- */
  { id: 'nu', cx:  44, cy: 490, w: 56, h: 38,
    label: [L.k('ν')] },

  { id: 'ell', cx: 540, cy: 490, w: 56, h: 38,
    label: [L.v('ℓ')] }
];

/* ---------- edges ----------------------------------------------------
 * One entry for each edge of refs.json, by id, in the order they are drawn,
 * later ones on top. What an edge states is in graph.js, and RELATION_LOOK
 * below says how each kind is drawn; here is only where it runs.
 * route: optional explicit routing.
 *        {type:'poly', pts:[[x,y],...]}   straight segments through the points
 *        {type:'round', pts:[[x,y],...], r}  the same, each corner replaced by
 *            a quadratic arc that starts and ends up to r before it
 *        {type:'bez', pts:[p0, p1, p2, p3]}  one cubic, ends exactly p0, p3
 *        {type:'curve', p1:[x,y], p2:[x,y]}  cubic control points,
 *            endpoints computed from the node boxes
 *        {type:'quad', c:[x,y]}  quadratic control point
 * Explicit end points sit 0.5 outside the box, at a chosen place on its
 * side, so that the arrows meeting one side are spread along it.
 * -------------------------------------------------------------------- */
const EDGE_LAYOUT = [
  /* ---- main chain ---- */
  { id: 'delta-gamma' },
  { id: 'gamma-s' },
  /* s <= b <= 4s: the two agree up to a constant factor, so this is drawn
     as a double line rather than an arrow. */
  { id: 's-b' },
  { id: 'b-c' },
  { id: 'c-z' },

  /* the one interactive edge */
  { id: 'z-grl',
    aria: 'View proof that z is O of g sub rl' },

  { id: 'grl-g' },
  { id: 'g-nHk' },
  { id: 'nHk-nlogs' },

  /* ---- b / v / r ---- */
  { id: 's-chi' },
  { id: 'chi-r' },
  { id: 'chi-v' },

  { id: 'b-v' },
  /* r's bottom, left to right: v -> r in, then r ⇢ c and r ⇢ ℓ out */
  { id: 'v-r',
    route: { type: 'poly', pts: [[489.5, 264], [603, 179.5]] } },

  /* ---- the bijective BWT ----
     b = O(r_B): the run-length compressed BBWT induces a bidirectional macro
     scheme, exactly as the RLBWT does for r. */
  { id: 'b-rB' },
  /* r = o(r_B) on the even Fibonacci words. The reverse separation is known
     only for the BWT without an end marker, not for this figure's r, so the
     arrow has one head. Straight from r's left edge into r_B's top. */
  { id: 'r-rB',
    route: { type: 'poly', pts: [[591.5, 171], [384, 250.5]] } },
  /* g_rl's top, left to right: v -> g_rl in, g_rl ⇢ z_no and
     g_rl -> δ log(n/δ) out, z_e ⇢ g_rl in */
  { id: 'v-grl',
    route: { type: 'poly', pts: [[489.5, 276], [680, 360.5]] } },

  /* ---- Lempel-Ziv variants ---- */
  { id: 'z-zno' },
  { id: 'zno-zend' },
  { id: 'zend-ze' },
  { id: 'zend-g',
    route: { type: 'poly', pts: [[718, 289.5], [816, 360.5]] } },
  /* Proved only for the original LZ-End, which ends every phrase with an explicit
     character (Kreft & Navarro Cor. 3.12); kept as in Navarro's figure, with the
     caveat in the legend and an Open row on the edge's page. */
  { id: 'ze-nHk' },
  { id: 'ze-dlog2',
    route: { type: 'poly', pts: [[825, 250.5], [929.5, 160]] } },

  /* ---- grammars ---- */
  /* straight up the gap between z_end and z_e */
  { id: 'grl-dlog',
    route: { type: 'poly', pts: [[716, 360.5], [800, 179.5]] } },
  { id: 'g-e',
    route: { type: 'poly', pts: [[854.5, 372], [986, 289.5]] } },
  { id: 'g-glog',
    route: { type: 'poly', pts: [[842, 360.5], [946, 229.5]] } },
  { id: 'r-e',
    route: { type: 'poly', pts: [[640.5, 168], [961.5, 266]] } },

  /* r = O(δ log(n/δ) log δ), over δ log(n/δ) */
  { id: 'r-dloglog',
    route: { type: 'poly', pts: [[630, 140.5], [929.5, 80]] } },

  /* ---- delta / gamma derived measures ----
     Into the left of the column, top to bottom: r and δ log(n/δ) into
     δ log(n/δ) log δ, δ log(n/δ) and then z_e into δ log²(n/δ). */
  { id: 'dlog-dlog2',
    route: { type: 'poly', pts: [[886.5, 152], [929.5, 143]] } },
  { id: 'dlog-dloglog',
    route: { type: 'poly', pts: [[860, 140.5], [929.5, 96]] } },
  { id: 'dlog-glog',
    route: { type: 'poly', pts: [[886.5, 168], [929.5, 208]] } },

  /* ---- L-systems and NU-systems ---- */
  /* ν's right edge: ν -> b leaves above ν -> ℓ; ℓ ⇢ δ leaves ℓ above the
     tip of ν -> ℓ, so the two arrows at ℓ's left do not cross */
  { id: 'nu-ell',
    route: { type: 'poly', pts: [[72.5, 500], [511.5, 500]] } },
  { id: 'nu-b',
    route: { type: 'poly', pts: [[72.5, 480], [316, 399.5]] } },
  /* bowed 20 below the straight line, to keep clear of z_e ⇢ ℓ */
  { id: 'ell-g',
    route: { type: 'bez', pts: [[568.5, 502], [663, 492.6], [747.5, 458.4], [822, 399.5]] } },

  /* ---- dotted: separations only ---- */
  { id: 'grl-zno',
    route: { type: 'poly', pts: [[695, 360.5], [625, 289.5]] } },
  /* Same caveat as z_e -> nH_k/log n: the survey's transfer of Bille et al.'s family is
     for the original LZ-End; kept as in Navarro's figure. */
  { id: 'ze-grl',
    route: { type: 'poly', pts: [[790, 289.5], [726, 360.5]] } },
  { id: 'r-c',
    route: { type: 'poly', pts: [[618, 179.5], [455, 360.5]] } },
  /* Shibata & Fujie 2026 Thms 17-18 (arXiv v3) give z = o(v) on a family; Navarro, Ochoa &
     Prezza 2021 gave v = o(z) on another. So z and v are incomparable. */
  { id: 'z-v' },
  /* ν and δ are incomparable: δ = o(ν) on 𝒮ᵖₙ, ν = o(δ) on s_d. One
     double-headed arrow, as for z and v; each half takes the colour of its
     own family. Both families are in Navarro and Urbina's row, so with every
     family shown the arrow is one colour; picking either family lights its
     half only. Left of centre, to leave room for ℓ ⇢ δ at δ's bottom. */
  { id: 'delta-nu',
    route: { type: 'poly', pts: [[32, 399.5], [32, 470.5]] } },
  /* straight, 14 under the corner of γ */
  { id: 'ell-delta',
    route: { type: 'poly', pts: [[511.5, 486], [48, 399.5]] } },

  /* ---- chi's incomparabilities ----
     Corollary 8 of the suffixient-sets paper makes chi incomparable to all of
     {z, z_no, z_e, z_end, v, g, g_rl, c}: sixteen separations. Only ONE new
     arrow is drawn for them, because Figure 1 of that paper omits a separation
     exactly when a SOLID arrow already carries an existing dotted one to it:

       g  = o(chi) : g -> nH_k/log n -> n/log_sigma n (solid), then
                     n/log_sigma n -> chi (dotted)        [not drawn]
       chi = o(c)  : chi -> r (solid), then r -> c (dotted)   [not drawn]

     z_e is the exception with no such carrier: z_e = O(n/log_sigma n) is not
     established for the variant used here — the known bound is for the variant
     that appends the next non-matching character — which is why the source
     proves it separately (Lemma 18) and draws the arrow, and so do we. */
  /* up between r and δ log(n/δ), left along y = 105 above the top row, down
     into the top of chi */
  { id: 'ze-chi',
    route: { type: 'round', r: 40,
             pts: [[795, 250.5], [707, 215], [707, 105], [388, 105], [388, 140.5]] } },

  /* n/log_σ n = o(χ) on some families — routed around the top */
  { id: 'nlogs-chi',
    route: { type: 'round', r: 60,
             pts: [[1219.5, 372], [1245.5, 350], [1245.5, 40], [366, 40], [366, 140.5]] } },

  /* three separations against ℓ, coming in from above. The published figure
     merges these into a single polyline; they are three distinct relations
     and are drawn separately here. r ⇢ ℓ comes down the gap between z_no and
     z_end and across the main row left of g_rl; g_rl ⇢ ℓ leaves g_rl's
     bottom; z_e ⇢ ℓ crosses g_rl -> g and passes under g_rl. */
  { id: 'r-ell',
    route: { type: 'round', r: 40, pts: [[636, 179.5], [649, 215], [649, 330], [528, 470.5]] } },
  { id: 'grl-ell',
    route: { type: 'poly', pts: [[688, 399.5], [550, 470.5]] } },
  { id: 'ze-ell',
    route: { type: 'round', r: 30, pts: [[805, 289.5], [770, 380], [738, 420], [568.5, 482]] } }
];

/* ---------- the graph ------------------------------------------------
 * What the figure shows comes from graph.js, which make-pages.py generates
 * from refs.json: each measure's symbol, whether it is a derived upper
 * bound, its shade, how hard it is to compute, and what each edge states. This file
 * adds only how to draw it: the layouts above and the looks below.
 * -------------------------------------------------------------------- */
const GRAPH = window.GRAPH_DATA;

/* X = O(Y) is an arrow, X = Theta(Y) a double line without a head, a
   separation (X = o(Y) on some family) a dotted arrow, and separations both
   ways a dotted arrow with two heads. */
const RELATION_LOOK = {
  O:            { style: 'solid' },
  Theta:        { style: 'equiv' },
  separation:   { style: 'dotted' },
  incomparable: { style: 'dotted', bidi: true }
};
/* The Complexity box's badge for each value: badge--easy reads O(n),
   badge--hard reads NP. */
const COMPLEXITY_LOOK = { linear_time: 'easy', np_hard: 'hard' };

/* The layout entries that graph.js has, in layout order. make-pages.py
   --check reports the same mismatches before they get this far. */
function laidOut(layout, facts, what) {
  layout.forEach(l => {
    if (!facts[l.id]) console.error(`app.js lays out ${what} ${l.id}, which graph.js does not have`);
  });
  Object.keys(facts).forEach(id => {
    if (!layout.some(l => l.id === id)) console.error(`graph.js has ${what} ${id}, which app.js does not lay out`);
  });
  return layout.filter(l => facts[l.id]);
}
const NODES = laidOut(NODE_LAYOUT, GRAPH.nodes, 'node').map(l => {
  const g = GRAPH.nodes[l.id];
  return Object.assign({ derived: g.derived, symbol: g.symbol, shade: g.shade,
                         compute: COMPLEXITY_LOOK[g.complexity] }, l);
});
const EDGES = laidOut(EDGE_LAYOUT, GRAPH.edges, 'edge').map(l => {
  const g = GRAPH.edges[l.id];
  return Object.assign({ from: g.from, to: g.to }, RELATION_LOOK[g.relation], l);
});

/* =====================================================================
 * Rendering
 * ===================================================================== */

const SVG_NS = 'http://www.w3.org/2000/svg';
const byId = {};
NODES.forEach(n => { byId[n.id] = n; });

function el(name, attrs, parent) {
  const e = document.createElementNS(SVG_NS, name);
  for (const k in attrs) {
    if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
  }
  if (parent) parent.appendChild(e);
  return e;
}

/** Point where the ray from the node centre towards (tx,ty) leaves the box. */
function boxExit(node, tx, ty, pad) {
  pad = pad || 0;
  const dx = tx - node.cx, dy = ty - node.cy;
  if (dx === 0 && dy === 0) return [node.cx, node.cy];
  const hw = node.w / 2 + pad, hh = node.h / 2 + pad;
  const sx = dx === 0 ? Infinity : hw / Math.abs(dx);
  const sy = dy === 0 ? Infinity : hh / Math.abs(dy);
  const s = Math.min(sx, sy);
  return [node.cx + dx * s, node.cy + dy * s];
}

/** Build the `d` attribute for an edge, and return it with its endpoints. */
function edgePath(edge) {
  const a = byId[edge.from], b = byId[edge.to];
  const r = edge.route;

  if (r && r.type === 'poly') {
    const pts = r.pts;
    return 'M' + pts.map(p => p[0] + ',' + p[1]).join(' L');
  }
  if (r && r.type === 'bez') {
    const [p0, p1, p2, p3] = r.pts;
    return `M${p0[0]},${p0[1]} C${p1[0]},${p1[1]} ${p2[0]},${p2[1]} ${p3[0]},${p3[1]}`;
  }
  if (r && r.type === 'round') {
    const pts = r.pts, f = v => +v.toFixed(2);
    const toward = (a, b, d) => {
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      return [f(a[0] + (b[0] - a[0]) * d / l), f(a[1] + (b[1] - a[1]) * d / l)];
    };
    let d = `M${pts[0][0]},${pts[0][1]}`;
    for (let i = 1; i < pts.length - 1; i++) {
      const a = pts[i - 1], v = pts[i], b = pts[i + 1];
      const k = Math.min(r.r, Math.hypot(v[0] - a[0], v[1] - a[1]) / 2, Math.hypot(b[0] - v[0], b[1] - v[1]) / 2);
      const s0 = toward(v, a, k), e0 = toward(v, b, k);
      d += ` L${s0[0]},${s0[1]} Q${v[0]},${v[1]} ${e0[0]},${e0[1]}`;
    }
    const z = pts[pts.length - 1];
    return d + ` L${z[0]},${z[1]}`;
  }
  if (r && r.type === 'curve') {
    const start = boxExit(a, r.p1[0], r.p1[1], 1.5);
    const end   = boxExit(b, r.p2[0], r.p2[1], 1.5);
    return `M${start[0]},${start[1]} C${r.p1[0]},${r.p1[1]} ${r.p2[0]},${r.p2[1]} ${end[0]},${end[1]}`;
  }
  if (r && r.type === 'quad') {
    const start = boxExit(a, r.c[0], r.c[1], 1.5);
    const end   = boxExit(b, r.c[0], r.c[1], 1.5);
    return `M${start[0]},${start[1]} Q${r.c[0]},${r.c[1]} ${end[0]},${end[1]}`;
  }
  const start = boxExit(a, b.cx, b.cy, 1.5);
  const end   = boxExit(b, a.cx, a.cy, 1.5);
  return `M${start[0]},${start[1]} L${end[0]},${end[1]}`;
}

/** Render a label spec into an SVG <text> element. */
function renderLabel(parent, spec, cx, cy, fill) {
  const text = el('text', {
    x: cx, y: cy, fill,
    'text-anchor': 'middle',
    'dominant-baseline': 'central',
    class: 'node-label'
  }, parent);
  spec.forEach(run => {
    if (run.sub !== undefined) {
      el('tspan', { class: 'sub', dy: '0.32em' }, text).textContent = run.sub;
      el('tspan', { dy: '-0.32em' }, text).textContent = '​';
    } else if (run.sup !== undefined) {
      el('tspan', { class: 'sup', dy: '-0.45em' }, text).textContent = run.sup;
      el('tspan', { dy: '0.45em' }, text).textContent = '​';
    } else if (run.v !== undefined) {
      el('tspan', { class: 'var' }, text).textContent = run.v;
    } else if (run.k !== undefined) {
      el('tspan', { class: 'greek' }, text).textContent = run.k;
    } else {
      el('tspan', null, text).textContent = run.t;
    }
  });
  return text;
}

/* ---------- detail pages --------------------------------------------
 * Every node and every edge has a page.  The URL is derived from the id,
 * so adding content is purely a matter of filling in the file — nothing
 * in the graph has to change.
 * ------------------------------------------------------------------- */
function edgeId(edge)  { return edge.id || (edge.from + '-' + edge.to); }
function nodeUrl(node) { return 'nodes/' + node.id + '.html'; }
function edgeUrl(edge) { return 'edges/' + edgeId(edge) + '.html'; }

function speak(node) { return node.speak || node.id.replace(/_/g, ' '); }

/* ---------- focus and activation ------------------------------------
 * SVG <a> elements are a minefield: in some engines they take DOM focus
 * (document.activeElement is correct) but fire no focus/focusin event and
 * never match :focus or :hover.  So none of the interaction state is
 * allowed to depend on those.  Instead we mirror the state onto explicit
 * classes, re-derived from document.activeElement after every key or
 * pointer interaction, and we handle Enter/Space at the document level.
 * ------------------------------------------------------------------- */
const interactives = [];   // { a, href }
let usingKeyboard = false; // gives the focus ring :focus-visible semantics

function syncFocusState() {
  const active = document.activeElement;
  interactives.forEach(entry => {
    const shouldShow = (entry.a === active) && usingKeyboard;
    entry.a.classList.toggle('is-focus', shouldShow);
  });
}

document.addEventListener('keydown', ev => {
  if (ev.key === 'Tab') usingKeyboard = true;

  const entry = interactives.find(e => e.a === document.activeElement);
  if (entry && (ev.key === 'Enter' || ev.key === ' ' || ev.key === 'Spacebar')) {
    ev.preventDefault();
    window.location.href = entry.href;
    return;
  }
  // Focus moves as the default action of Tab, so re-derive on the next tick.
  setTimeout(syncFocusState, 0);
}, true);

document.addEventListener('mousedown', () => {
  usingKeyboard = false;
  setTimeout(syncFocusState, 0);
}, true);

window.addEventListener('blur', () => { usingKeyboard = false; syncFocusState(); });

/** Wrap a rendered item in an <a>. No hover treatment, by design: every
    node and edge is a link, so highlighting on hover would be constant
    noise. Keyboard focus is still shown. */
function makeInteractive(group, href, kind, ariaLabel) {
  const a = el('a', {
    href,
    class: 'hit hit--' + kind,
    tabindex: '0',
    role: 'link',
    'aria-label': ariaLabel
  });
  // Some engines still want xlink:href on SVG anchors.
  a.setAttributeNS('http://www.w3.org/1999/xlink', 'xlink:href', href);

  group.parentNode.replaceChild(a, group);
  a.appendChild(group);

  interactives.push({ a, href });

  /* Kept for engines that do fire these on SVG anchors; syncFocusState()
     covers the ones that do not. */
  a.addEventListener('focus', () => setTimeout(syncFocusState, 0));
  a.addEventListener('blur',  () => setTimeout(syncFocusState, 0));

  return a;
}

function render() {
  const svg = document.getElementById('fig9');

  /* --- defs: arrowhead + hatch pattern for r --- */
  const defs = el('defs', null, svg);
  // auto-start-reverse lets the same marker serve as a tail head on the
  // double-headed dotted edges that mark incomparability.
  const marker = el('marker', {
    id: 'arrow', viewBox: '0 0 12 7', refX: '12', refY: '3.5',
    markerWidth: '11', markerHeight: '6.5',
    markerUnits: 'userSpaceOnUse', orient: 'auto-start-reverse'
  }, defs);
  el('path', { d: 'M0,0 L12,3.5 L0,7 Z', fill: '#000' }, marker);

  const pat = el('pattern', {
    id: 'hatch', width: '7', height: '7',
    patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)'
  }, defs);
  el('rect', { width: '7', height: '7', fill: '#d4d4d4' }, pat);
  el('line', { x1: '0', y1: '0', x2: '0', y2: '7', stroke: '#9a9a9a', 'stroke-width': '2.6' }, pat);

  /* --- layers: edges below, nodes above --- */
  const edgeLayer = el('g', { class: 'layer-edges' }, svg);
  const nodeLayer = el('g', { class: 'layer-nodes' }, svg);

  /* Points covered by arrowheads. The marker is 11 units long, so sampling
     the tip alone under-reports: we walk back along the path. Badges are
     placed to avoid these. */
  const arrowZones = [];
  function recordHead(path, atStart) {
    const len = path.getTotalLength();
    for (let d = 0; d <= 13; d += 2) {
      const p = path.getPointAtLength(atStart ? d : Math.max(0, len - d));
      arrowZones.push(p);
    }
  }

  /* --- edges --- */
  const edgeEls = [];   // { edge, id, a, line } for the family colouring
  EDGES.forEach(edge => {
    const id = edgeId(edge);
    const d = edgePath(edge);
    const g = el('g', {
      class: 'edge edge--' + edge.style,
      'data-edge': id
    }, edgeLayer);

    // Generous invisible hit area so the whole edge is clickable.
    el('path', { d, class: 'edge-hit', fill: 'none' }, g);
    el('path', { d, class: 'edge-focus', fill: 'none' }, g);
    el('path', {
      d, fill: 'none', class: 'edge-line',
      'marker-end': edge.style === 'equiv' ? null : 'url(#arrow)',
      'marker-start': edge.bidi ? 'url(#arrow)' : null
    }, g);
    if (edge.style === 'equiv') {
      // splits the thick stroke above into two parallel lines
      el('path', { d, fill: 'none', class: 'edge-line-gap' }, g);
    }

    const line = g.querySelector('.edge-line');
    if (edge.style !== 'equiv') {
      recordHead(line, false);
      if (edge.bidi) recordHead(line, true);
    }

    const a = byId[edge.from], b = byId[edge.to];
    const rel = edge.style === 'equiv'
      ? `${speak(a)} is Theta of ${speak(b)}, equal up to a constant factor`
      : edge.bidi
        ? `${speak(a)} and ${speak(b)} are incomparable`
        : edge.style === 'solid'
          ? `${speak(a)} is O of ${speak(b)}`
          : `a family where ${speak(a)} is little-o of ${speak(b)}`;
    const ea = makeInteractive(g, edge.detail || edgeUrl(edge), 'edge',
      edge.aria || `View details for the relation ${rel}`);
    if (a.derived || b.derived) ea.classList.add('is-derived');
    // Tagged on the anchor, not the inner group, so display:none also takes the
    // edge out of the tab order — same reason as is-derived.
    if (edge.style === 'dotted') ea.classList.add('is-dotted');
    edgeEls.push({ edge, id, a: ea, line });
  });

  /* --- nodes --- */
  const placedBadges = [];
  NODES.forEach(node => {
    const sh = SHADES[node.shade];
    const g = el('g', {
      class: 'node node--' + node.shade,
      'data-node': node.id
    }, nodeLayer);

    el('rect', {
      x: node.cx - node.w / 2 - 5, y: node.cy - node.h / 2 - 5,
      width: node.w + 10, height: node.h + 10, rx: 15,
      class: 'node-focus', fill: 'none'
    }, g);
    el('rect', {
      x: node.cx - node.w / 2, y: node.cy - node.h / 2,
      width: node.w, height: node.h, rx: 11,
      fill: sh.fill, class: 'node-box'
    }, g);
    renderLabel(g, node.label, node.cx, node.cy, sh.text);

    if (node.compute) {
      const w = node.compute === 'hard' ? 26 : 32, h = 15;
      const top = node.cy - node.h / 2, bot = node.cy + node.h / 2;
      // Candidates in preference order: centred above first, then the
      // smallest sideways nudge that clears, then the same below. Trying the
      // offsets in increasing order keeps each badge as close to centred as
      // its neighbours allow.
      const cands = [];
      for (const y of [top - h - 4, bot + 4]) {
        for (const dx of [0, -10, 10, -14, 14, -18, 18, -24, 24, -30, 30]) {
          cands.push([node.cx - w / 2 + dx, y]);
        }
      }
      const clash = (x, y) => {
        const m = 3;
        if (arrowZones.some(p => p.x > x - m && p.x < x + w + m &&
                                 p.y > y - m && p.y < y + h + m)) return true;
        if (NODES.some(o => x < o.cx + o.w / 2 && x + w > o.cx - o.w / 2 &&
                            y < o.cy + o.h / 2 && y + h > o.cy - o.h / 2)) return true;
        return placedBadges.some(r => x < r.x1 && x + w > r.x0 && y < r.y1 && y + h > r.y0);
      };
      const spot = cands.find(([x, y]) => !clash(x, y)) || cands[0];
      const bx = spot[0], by = spot[1];
      placedBadges.push({ x0: bx, y0: by, x1: bx + w, y1: by + h });
      const bg = el('g', { class: 'badge badge--' + node.compute }, g);
      el('rect', { x: bx, y: by, width: w, height: h, rx: 7.5, class: 'badge-box' }, bg);
      const bt = el('text', {
        x: bx + w / 2, y: by + h / 2, class: 'badge-text',
        'text-anchor': 'middle', 'dominant-baseline': 'central'
      }, bg);
      bt.textContent = node.compute === 'hard' ? 'NP' : 'O(n)';
    }

    const na = makeInteractive(g, node.detail || nodeUrl(node), 'node',
      node.aria || `View details for the measure ${speak(node)}`);
    if (node.derived) na.classList.add('is-derived');
  });

  /* Crop the viewBox to whatever is currently drawn. getBBox() ignores
     display:none children, so hiding a group reclaims its space instead of
     leaving a hole. */
  function fitViewBox() {
    const b = svg.getBBox();
    const p = 12;
    svg.setAttribute('viewBox',
      [Math.round(b.x - p), Math.round(b.y - p),
       Math.round(b.width + 2 * p), Math.round(b.height + 2 * p)].join(' '));
  }

  const families = setupFamilies(svg, defs, edgeEls, arrowZones, placedBadges, () => fitViewBox());

  /* --- checkboxes above the figure --- */
  const familyBox  = document.getElementById('toggle-families');
  const derivedBox = document.getElementById('toggle-derived');
  const computeBox = document.getElementById('toggle-compute');
  const dottedBox  = document.getElementById('toggle-dotted');
  const apply = () => {
    if (derivedBox) svg.classList.toggle('hide-derived', !derivedBox.checked);
    if (computeBox) svg.classList.toggle('show-compute', computeBox.checked);
    if (dottedBox)  svg.classList.toggle('hide-dotted', !dottedBox.checked);
    // The arrow key above the figure names only the kinds of arrow on it.
    document.querySelectorAll('.arrow-key .ak-dotted').forEach(it => {
      it.hidden = !!dottedBox && !dottedBox.checked;
    });
    families.apply(!!(familyBox && familyBox.checked));
    fitViewBox();
  };
  if (derivedBox) derivedBox.addEventListener('change', apply);
  if (computeBox) computeBox.addEventListener('change', apply);
  if (dottedBox)  dottedBox.addEventListener('change', apply);
  if (familyBox)  familyBox.addEventListener('change', apply);
  apply();
  /* Coming back to the page with Back or Forward, when the browser reloads it
     rather than restoring it from its back/forward cache, the browser puts
     each box back the way the reader left it — but only after
     DOMContentLoaded, so the apply() above has drawn the defaults. pageshow
     fires after that restore: draw again from what the boxes now say. */
  window.addEventListener('pageshow', apply);
}

/* =====================================================================
 * Separating families
 *
 * families.js (generated by make-pages.py from families.json and the
 * `family` field of each separation row in refs.json) says which family
 * separates each arrow, and how each measure grows on the families whose
 * sources state values: what a paper states, plus what follows from that
 * along the solid arrows. The checkbox colours each arrow by its family's
 * row of the key; a family picked in the key keeps only its own arrows
 * strong and shows its growth on every measure. Colour is never the only
 * cue: the key names every family, and a picked family shows up as thick
 * lines and text badges.
 * ===================================================================== */
function luminance(hex) {
  const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
/** Black or white, whichever reads better on `hex`. */
function inkOn(hex) {
  const L = luminance(hex);
  return (L + 0.05) / 0.05 >= 1.05 / (L + 0.05) ? '#000' : '#fff';
}

function setupFamilies(svg, defs, edgeEls, arrowZones, placedBadges, refit) {
  const FAM = window.FAMILY_DATA;
  const box = document.getElementById('toggle-families');
  const key = document.getElementById('family-key');
  if (!FAM || !key) {
    if (box) box.closest('label').hidden = true;
    return { apply() {} };
  }
  const famById = {}, rowById = {};
  FAM.rows.forEach(r => { rowById[r.id] = r; });
  // A family takes the colour of its row of the key.
  FAM.families.forEach(f => { f.colour = rowById[f.row].colour; famById[f.id] = f; });

  // The opacity of an arrow that is not the picked family's (styles.css,
  // #fig9.family-focus); a half of a double-headed arrow fades to it too.
  const FADED = 0.14;
  // One arrowhead per colour, so the head matches its line.
  Object.keys(FAM.palette).forEach(name => {
    const mk = el('marker', {
      id: 'arrow-' + name, viewBox: '0 0 12 7', refX: '12', refY: '3.5',
      markerWidth: '11', markerHeight: '6.5',
      markerUnits: 'userSpaceOnUse', orient: 'auto-start-reverse'
    }, defs);
    el('path', { d: 'M0,0 L12,3.5 L0,7 Z', fill: FAM.palette[name].line }, mk);
    // Faded like an arrow that is not the picked family's: for the half of a
    // double-headed arrow that the picked family does not separate.
    const faint = el('marker', {
      id: 'arrow-' + name + '-faint', viewBox: '0 0 12 7', refX: '12', refY: '3.5',
      markerWidth: '11', markerHeight: '6.5',
      markerUnits: 'userSpaceOnUse', orient: 'auto-start-reverse'
    }, defs);
    el('path', { d: 'M0,0 L12,3.5 L0,7 Z', fill: FAM.palette[name].line, 'fill-opacity': FADED }, faint);
  });

  /* How each arrow is coloured. The half of a double-headed arrow that ends
     at a node takes the family on which that node is the larger side. */
  const plan = [];
  edgeEls.forEach(entry => {
    const info = FAM.edges[entry.id];
    if (!info) return;
    const bidi = !!entry.edge.bidi;
    const endF = info.to.length ? famById[info.to[0]] : null;
    const startF = bidi && info.from.length ? famById[info.from[0]] : null;
    if (!endF && !startF) return;
    const endC = endF ? endF.colour : null, startC = startF ? startF.colour : null;
    let stroke = FAM.palette[endC || startC].line;
    if (bidi && endC && startC && endC !== startC) {
      const len = entry.line.getTotalLength();
      const p0 = entry.line.getPointAtLength(0), p1 = entry.line.getPointAtLength(len);
      const gid = 'fam-split-' + entry.id;
      const gr = el('linearGradient', {
        id: gid, gradientUnits: 'userSpaceOnUse', x1: p0.x, y1: p0.y, x2: p1.x, y2: p1.y
      }, defs);
      el('stop', { offset: '0.5', 'stop-color': FAM.palette[startC].line }, gr);
      el('stop', { offset: '0.5', 'stop-color': FAM.palette[endC].line }, gr);
      stroke = 'url(#' + gid + ')';
    }
    const fams = info.to.concat(bidi ? info.from : []);
    plan.push({ entry, stroke, endC: endC || startC, startC: startC || endC, fams,
                halves: bidi ? { end: info.to, start: info.from } : null });
  });

  /* A double-headed arrow is two separations, one per half: the half that
     ends at a node is the family's on which that node is the larger side.
     Picking one of them keeps its own half and fades the other, head
     included, so the arrow never reads as one family separating both ways.
     The fade is a gradient along the chord, split at its middle, as for the
     two colours of the halves. */
  const halfGrads = {};
  function halfStroke(p, side) {
    const gid = 'fam-half-' + p.entry.id + '-' + side;
    if (!halfGrads[gid]) {
      const line = p.entry.line, len = line.getTotalLength();
      const p0 = line.getPointAtLength(0), p1 = line.getPointAtLength(len);
      const gr = el('linearGradient', {
        id: gid, gradientUnits: 'userSpaceOnUse', x1: p0.x, y1: p0.y, x2: p1.x, y2: p1.y
      }, defs);
      const sc = FAM.palette[p.startC].line, ec = FAM.palette[p.endC].line;
      const so = side === 'start' ? 1 : FADED, eo = side === 'end' ? 1 : FADED;
      el('stop', { offset: '0', 'stop-color': sc, 'stop-opacity': so }, gr);
      el('stop', { offset: '0.5', 'stop-color': sc, 'stop-opacity': so }, gr);
      el('stop', { offset: '0.5', 'stop-color': ec, 'stop-opacity': eo }, gr);
      el('stop', { offset: '1', 'stop-color': ec, 'stop-opacity': eo }, gr);
      halfGrads[gid] = true;
    }
    return 'url(#' + gid + ')';
  }
  function paintHalves(p, side) {
    const line = p.entry.line;
    line.style.stroke = side ? halfStroke(p, side) : p.stroke;
    line.setAttribute('marker-end', `url(#arrow-${p.endC}${side === 'start' ? '-faint' : ''})`);
    line.setAttribute('marker-start', `url(#arrow-${p.startC}${side === 'end' ? '-faint' : ''})`);
  }

  /* Growth badges, one set per family with values, on the ends of that
     family's arrows only: the values that show the separations it witnesses.
     (Every measure's value is on the claims page.) Each says how its
     measure grows on the family: Θ(…) filled in the family's hue, darker as
     the growth is larger; a one-sided O(…) or Ω(…) outlined; a dashed "—"
     where nothing is determined. Bold text marks a value a paper states for
     this family, as opposed to one that follows from those. Placed below
     each node where they fit, avoiding arrowheads, boxes and the compute
     badges. */
  const badgeSets = {};
  const nodeName = n => n.symbol || speak(n);
  FAM.families.filter(f => f.profile).forEach(f => {
    const grp = el('g', { class: 'fam-badges' }, svg);
    const ramp = FAM.palette[f.colour].ramp;
    const mine = [];
    const ends = new Set();
    plan.forEach(p => {
      if (p.fams.indexOf(f.id) >= 0) { ends.add(p.entry.edge.from); ends.add(p.entry.edge.to); }
    });
    NODES.forEach(node => {
      if (node.derived || !ends.has(node.id)) return;
      const v = FAM.values[f.id][node.id];
      if (!v) return;
      const exact = v.level !== null && v.level !== undefined;
      const open = v.kind === 'open';
      const bg = el('g', {
        class: 'fam-badge fam-badge--' + v.kind + (open ? '' : exact ? '' : ' fam-badge--bound'),
        'data-node': node.id
      }, grp);
      el('title', null, bg).textContent = open
        ? `${nodeName(node)} on ${f.name}: not determined. ${v.note}`
        : `${nodeName(node)} on ${f.name}: ${v.text}. ${v.note}`;
      const rect = el('rect', { rx: 7.5, height: 15, class: 'fam-badge-box' }, bg);
      const tx = el('text', {
        class: 'fam-badge-text', 'text-anchor': 'middle', 'dominant-baseline': 'central'
      }, bg);
      tx.textContent = v.text;
      const w = Math.max(20, Math.ceil(tx.getComputedTextLength()) + 12), h = 15;
      const top = node.cy - node.h / 2, bot = node.cy + node.h / 2;
      const cands = [];
      // Below first, dropping a little further before trying above: a badge
      // above a node can read as belonging to the node over it.
      for (const y of [bot + 4, bot + 12, bot + 20, top - h - 4]) {
        for (const dx of [0, -10, 10, -16, 16, -24, 24, -32, 32]) {
          cands.push([node.cx - w / 2 + dx, y]);
        }
      }
      const clash = (x, y) => {
        const m = 2;
        if (arrowZones.some(p => p.x > x - m && p.x < x + w + m &&
                                 p.y > y - m && p.y < y + h + m)) return true;
        if (NODES.some(o => x < o.cx + o.w / 2 + 2 && x + w > o.cx - o.w / 2 - 2 &&
                            y < o.cy + o.h / 2 + 2 && y + h > o.cy - o.h / 2 - 2)) return true;
        return placedBadges.concat(mine).some(r =>
          x < r.x1 + 2 && x + w > r.x0 - 2 && y < r.y1 + 2 && y + h > r.y0 - 2);
      };
      const spot = cands.find(([x, y]) => !clash(x, y)) || cands[0];
      mine.push({ x0: spot[0], y0: spot[1], x1: spot[0] + w, y1: spot[1] + h });
      rect.setAttribute('x', spot[0]);
      rect.setAttribute('y', spot[1]);
      rect.setAttribute('width', w);
      tx.setAttribute('x', spot[0] + w / 2);
      tx.setAttribute('y', spot[1] + h / 2);
      // Inline styles, since the stylesheet's defaults would beat attributes.
      if (exact) {
        rect.style.fill = ramp[v.level];
        rect.style.stroke = ramp[ramp.length - 1];
        tx.style.fill = inkOn(ramp[v.level]);
      } else if (!open) {
        rect.style.stroke = ramp[2];
        rect.style.strokeWidth = '1.6';
      }
    });
    grp.style.display = 'none';
    badgeSets[f.id] = grp;
  });

  /* The key: one row per colour, every family a toggle button. A row of
     one family has no title: its button names it. */
  let picked = null;
  let shown = false;   // whether the arrows are coloured (the checkbox)
  const buttons = [];
  key.textContent = '';
  const rows = FAM.rows.map(r => ({
    colour: r.colour, title: r.title || null,
    fams: FAM.families.filter(f => f.row === r.id)
  })).filter(r => r.fams.length);
  function swatch(colour, dotted) {
    const s = document.createElement('span');
    s.className = 'fk-swatch' + (dotted ? ' fk-swatch--q' : '');
    s.style.borderTopColor = colour;
    s.setAttribute('aria-hidden', 'true');
    return s;
  }
  /* One line above the rows saying what the buttons do. It never changes, so
     picking a family does not move them; that family's own line appears
     below them. */
  /* Above the rows, one slot: what the buttons do, and once a family is
     picked, what bold means on its badges and where its definition is. The
     slot keeps the height of the longer of the two (styles.css), so picking
     a family does not move the buttons. */
  const top = document.createElement('div');
  top.className = 'fk-top';
  key.appendChild(top);
  const intro = document.createElement('p');
  intro.className = 'fk-intro';
  intro.textContent = 'Pick a family to highlight its separations.';
  top.appendChild(intro);
  const status = document.createElement('p');
  status.className = 'fk-status';
  status.setAttribute('aria-live', 'polite');
  top.appendChild(status);
  /* The rows, in two columns where the key is wide enough (styles.css):
     the classical families on the left, the families from single papers on
     the right. */
  const grid = document.createElement('div');
  grid.className = 'fk-rows';
  key.appendChild(grid);
  rows.forEach(row => {
    const div = document.createElement('div');
    div.className = 'fk-row';
    div.appendChild(swatch(FAM.palette[row.colour].line));
    if (row.title) {
      const lab = document.createElement('span');
      lab.className = 'fk-title';
      lab.textContent = row.title + ':';
      div.appendChild(lab);
    }
    row.fams.forEach(f => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'fk-btn';
      // Labels come from families.json and may carry <sub> or <sup>.
      b.innerHTML = f.label;
      b.setAttribute('aria-label', f.name);
      b.setAttribute('aria-pressed', 'false');
      b.title = f.name;
      b.addEventListener('click', () => { picked = picked === f.id ? null : f.id; update(); });
      let item = b;
      if (f.lead) {
        item = document.createElement('span');
        item.className = 'fk-group';
        const lead = document.createElement('span');
        lead.className = 'fk-title';
        lead.textContent = f.lead + ':';
        item.append(lead, b);
      }
      buttons.push({ b, f, row, item });
      div.appendChild(item);
    });
    row.div = div;
    grid.appendChild(div);
  });

  /* The boxes above the figure that hide an arrow, in the order they appear
     on the page; mirrors the hide-* rules in styles.css. */
  const HIDERS = [
    { cls: 'is-derived', off: 'hide-derived', box: '“Derived bounds”' },
    { cls: 'is-dotted',  off: 'hide-dotted',  box: '“Separation arrows”' }
  ];
  const hiddenBy = a => HIDERS.filter(h => svg.classList.contains(h.off) && a.classList.contains(h.cls));

  function update() {
    /* A family whose arrows the boxes above all hide has nothing to colour, so
       it leaves the key (and is no longer picked) until one of them is back.
       With the separations hidden, that is every family all of whose arrows
       are dotted. */
    const onScreen = new Set();
    plan.forEach(p => {
      if (!hiddenBy(p.entry.a).length) p.fams.forEach(id => onScreen.add(id));
    });
    if (picked && !onScreen.has(picked)) picked = null;
    buttons.forEach(({ item, f }) => { item.hidden = !onScreen.has(f.id); });
    rows.forEach(row => {
      row.div.hidden = buttons.every(({ item, row: r }) => r !== row || item.hidden);
    });
    // Half the rows left in each column, the left one taking the odd one out.
    grid.style.setProperty('--fk-rows', Math.ceil(rows.filter(r => !r.div.hidden).length / 2));
    svg.classList.toggle('family-focus', !!picked);
    // Only arrows actually on screen are highlighted; the rest are reported
    // apart, with the boxes that would bring them back.
    let hidden = 0;
    const needed = new Set(), shownEnds = new Set();
    plan.forEach(p => {
      const hit = !!picked && p.fams.indexOf(picked) >= 0;
      if (hit) {
        const by = hiddenBy(p.entry.a);
        if (by.length) { hidden++; by.forEach(h => needed.add(h)); } else {
          shownEnds.add(p.entry.edge.from);
          shownEnds.add(p.entry.edge.to);
        }
      }
      p.entry.a.classList.toggle('fam-hit', hit);
      if (p.halves && shown) {
        const inEnd = p.halves.end.indexOf(picked) >= 0;
        const inStart = p.halves.start.indexOf(picked) >= 0;
        paintHalves(p, hit && inEnd !== inStart ? (inEnd ? 'end' : 'start') : null);
      }
    });
    const toSee = n => 'tick ' + HIDERS.filter(h => needed.has(h)).map(h => h.box).join(' and ') +
      ` above to see ${n === 1 ? 'it' : 'them'}. `;
    Object.keys(badgeSets).forEach(id => {
      badgeSets[id].style.display = id === picked ? '' : 'none';
    });
    // Only the ends of arrows on screen: an arrow a box above hides takes its
    // badges with it.
    if (picked && badgeSets[picked]) {
      badgeSets[picked].querySelectorAll('.fam-badge').forEach(bg => {
        bg.style.display = shownEnds.has(bg.getAttribute('data-node')) ? '' : 'none';
      });
    }
    buttons.forEach(({ b, f }) => b.setAttribute('aria-pressed', String(f.id === picked)));
    /* The picked family: what bold means on its badges, and links to its
       definition and to every value's source. Its pressed button names it. */
    status.textContent = '';
    status.hidden = !picked;
    intro.hidden = !!picked;
    if (picked) {
      const f = famById[picked];
      // What bold means on its growth badges: the one thing about them their
      // own notation (Θ, or O and Ω) does not say. At the ends of the arrows
      // every non-bold value is derived along the arrows (hover gives the chain).
      if (f.profile) {
        const bold = document.createElement('strong');
        bold.textContent = 'Bold';
        status.append(bold, document.createTextNode(
          ' values are stated in a paper for this family; the others are derived here. '));
      }
      // A picked family always has an arrow on screen (see above).
      if (hidden) {
        status.appendChild(document.createTextNode(
          `${hidden === 1 ? 'One of its arrows is' : `${hidden} of its arrows are`} hidden: ` +
          toSee(hidden)));
      }
      const link = (href, text) => {
        const a = document.createElement('a');
        a.href = href;
        a.textContent = text;
        status.appendChild(a);
      };
      // The family's own page: its definition, and every value with its source.
      link('families/' + f.id + '.html', f.profile ? 'Definition, values and sources' : 'Definition');
      status.appendChild(document.createTextNode('.'));
    }
    refit();
  }

  return {
    apply(on) {
      shown = on;
      key.hidden = !on;
      svg.classList.toggle('show-families', on);
      plan.forEach(p => {
        const line = p.entry.line;
        line.style.stroke = on ? p.stroke : '';
        p.entry.a.classList.toggle('fam-coloured', on);
        if (p.entry.edge.style !== 'equiv') {
          line.setAttribute('marker-end', on ? `url(#arrow-${p.endC})` : 'url(#arrow)');
          if (p.entry.edge.bidi) {
            line.setAttribute('marker-start', on ? `url(#arrow-${p.startC})` : 'url(#arrow)');
          }
        }
      });
      if (!on) picked = null;
      update();
    }
  };
}

document.addEventListener('DOMContentLoaded', render);
