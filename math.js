/* Math rendering for every page: index.html, claims.html and the generated
 * detail pages all load this one file.
 *
 * With KaTeX available (it comes from a CDN, loaded with `defer` before this
 * file), each \( … \), \[ … \] and $$ … $$ span is typeset. Without it, the
 * spans are rewritten as readable plain text instead — Greek letters,
 * operators and arrows substituted in — so the pages stay usable offline.
 */
(function () {
  var OPEN = '\u0001', CLOSE = '\u0002', DOLLAR = '\u0003';

  function tex2text(s) {
    return s
      // Wrappers that only style their argument: keep the argument.
      .replace(/\\boldsymbol\{((?:[^{}]|\{[^{}]*\})*)\}/g, '$1')
      .replace(/\\mathcal\{([^}]*)\}/g, '$1')
      .replace(/\\big[lr]?(?![a-z])/g, '')
      // \delta\log n has no space in TeX; keep one in the text: δ log n.
      .replace(/([^\s(\[{,|])\\(log|max|min)\b/g, '$1 \\$2')
      .replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, '($1)/($2)')
      .replace(/\\sqrt\{([^{}]*)\}/g, '√($1)').replace(/\\sqrt\s*/g, '√')
      .replace(/\\bar\s*\{?([A-Za-z])\}?/g, '$1̄')
      .replace(/\\\{/g, OPEN).replace(/\\\}/g, CLOSE).replace(/\\\$/g, DOLLAR)
      .replace(/\\mathrm\{([^}]*)\}/g, '$1').replace(/\\text\{([^}]*)\}/g, '$1')
      .replace(/\\leftrightarrow/g, '↔').replace(/\\dashrightarrow/g, '⇢')
      .replace(/\\to\b|\\rightarrow/g, '→')
      .replace(/\\log/g, 'log').replace(/\\max/g, 'max').replace(/\\min/g, 'min')
      .replace(/\\delta/g, 'δ').replace(/\\Delta/g, 'Δ')
      .replace(/\\gamma/g, 'γ').replace(/\\Gamma/g, 'Γ')
      .replace(/\\sigma/g, 'σ').replace(/\\Sigma/g, 'Σ')
      .replace(/\\omega/g, 'ω').replace(/\\Omega/g, 'Ω')
      .replace(/\\varphi/g, 'φ').replace(/\\tau/g, 'τ').replace(/\\chi/g, 'χ').replace(/\\nu/g, 'ν').replace(/\\mu/g, 'μ')
      .replace(/\\ell/g, 'ℓ').replace(/\\epsilon/g, 'ε').replace(/\\lambda/g, 'λ')
      .replace(/\\rho/g, 'ρ').replace(/\\alpha/g, 'α')
      .replace(/\\approx/g, '≈').replace(/\\prec/g, '≺').replace(/\\mid/g, '|')
      .replace(/\\cdots/g, '⋯').replace(/\\dots/g, '…')
      .replace(/\\Theta/g, 'Θ')
      .replace(/\\leq|\\le\b/g, '≤').replace(/\\geq|\\ge\b/g, '≥')
      .replace(/\\cdot/g, '·').replace(/\\times/g, '×')
      .replace(/\\subseteq/g, '⊆').replace(/\\in\b/g, '∈')
      .replace(/\^\{2\}|\^2(?!\d)/g, '²').replace(/\^\{3\}|\^3(?!\d)/g, '³')
      .replace(/\b(log|max|min)(?=[A-Za-zΑ-Ωα-ωχℓ])/g, '$1 ')
      .replace(/\\,|\\;|\\!|\\ /g, ' ')
      .replace(/[{}]/g, '').replace(/\\/g, '')
      .replace(/\u0001/g, '{').replace(/\u0002/g, '}').replace(/\u0003/g, '$');
  }

  var SPAN = /(\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\$\$[\s\S]*?\$\$)/g;

  function fallback(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        var tag = n.parentNode && n.parentNode.nodeName;
        return tag === 'SCRIPT' || tag === 'STYLE'
          ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      }
    });
    var todo = [], n;
    while ((n = walker.nextNode())) {
      if (/\\\(|\\\[|\$\$/.test(n.nodeValue)) todo.push(n);
    }
    todo.forEach(function (node) {
      var frag = document.createDocumentFragment();
      node.nodeValue.split(SPAN).forEach(function (p) {
        if (/^(\\\(|\\\[|\$\$)/.test(p)) {
          var span = document.createElement('span');
          span.className = 'math-fallback';
          span.textContent = tex2text(p.slice(2, -2));
          frag.appendChild(span);
        } else if (p) {
          frag.appendChild(document.createTextNode(p));
        }
      });
      node.parentNode.replaceChild(frag, node);
    });
  }

  function render(root) {
    if (window.renderMathInElement) {
      window.renderMathInElement(root, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '\\[', right: '\\]', display: true },
          { left: '\\(', right: '\\)', display: false }
        ],
        throwOnError: false
      });
    } else {
      fallback(root);
    }
  }

  document.addEventListener('DOMContentLoaded', function () { render(document.body); });
})();
