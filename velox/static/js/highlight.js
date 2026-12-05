'use strict';

(() => {
  const PY_KEYWORDS = new Set([
    'from', 'import', 'as', 'async', 'await', 'def', 'class', 'return', 'with',
    'if', 'elif', 'else', 'for', 'in', 'while', 'try', 'except', 'finally',
    'raise', 'pass', 'break', 'continue', 'and', 'or', 'not', 'is', 'lambda',
    'True', 'False', 'None', 'yield', 'global', 'nonlocal', 'del', 'assert'
  ]);

  const PY_BUILTINS = new Set([
    'print', 'len', 'str', 'int', 'float', 'bool', 'dict', 'list', 'set', 'tuple',
    'enumerate', 'range', 'open', 'super', 'isinstance', 'type', 'asyncio', 'os',
    'SystemExit', 'Exception', 'ValueError', 'KeyError'
  ]);

  function esc(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function highlightPythonLine(line) {
    // Rich single-pass tokenizer:
    // 1. comments
    // 2. strings (with optional f/r/b/u prefix)
    // 3. decorators (@foo.bar)
    // 4. numbers
    // 5. keyword arguments (ident=)
    // 6. function / method calls (ident(...) )
    // 7. identifiers
    // 8. operators & punctuation
    const re = /(#.*$)|((?:[fFrRbBuU]{0,2})(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'))|(@[A-Za-z_][\w.]*)|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_]\w*\b)(?=\s*=(?!=))|(\b[A-Za-z_]\w*\b)(?=\s*\()|(\b[A-Za-z_]\w*\b)|([=+\-*/%&|^~<>!:.,()[\]{}]+)/g;
    let out = '';
    let last = 0;
    let m;
    while ((m = re.exec(line)) !== null) {
      if (m.index > last) out += esc(line.slice(last, m.index));
      const [full, comment, str, deco, num, kwarg, fnCall, ident, op] = m;
      if (comment) {
        out += `<span class="tok-com">${esc(comment)}</span>`;
      } else if (str) {
        // Highlight {expr} inside f-strings
        if (/^[fF]/.test(str)) {
          const inner = esc(str).replace(/(\{[^}]+\})/g, '<span class="tok-arg">$1</span>');
          out += `<span class="tok-str">${inner}</span>`;
        } else {
          out += `<span class="tok-str">${esc(str)}</span>`;
        }
      } else if (deco) {
        out += `<span class="tok-dec">${esc(deco)}</span>`;
      } else if (num) {
        out += `<span class="tok-num">${esc(num)}</span>`;
      } else if (kwarg) {
        if (PY_KEYWORDS.has(kwarg)) out += `<span class="tok-kw">${esc(kwarg)}</span>`;
        else out += `<span class="tok-arg">${esc(kwarg)}</span>`;
      } else if (fnCall) {
        if (PY_KEYWORDS.has(fnCall)) out += `<span class="tok-kw">${esc(fnCall)}</span>`;
        else if (/^[A-Z]/.test(fnCall)) out += `<span class="tok-cls">${esc(fnCall)}</span>`;
        else if (PY_BUILTINS.has(fnCall)) out += `<span class="tok-bi">${esc(fnCall)}</span>`;
        else out += `<span class="tok-fn">${esc(fnCall)}</span>`;
      } else if (ident) {
        if (PY_KEYWORDS.has(ident)) out += `<span class="tok-kw">${esc(ident)}</span>`;
        else if (/^[A-Z][A-Za-z0-9_]*$/.test(ident)) out += `<span class="tok-cls">${esc(ident)}</span>`;
        else if (PY_BUILTINS.has(ident)) out += `<span class="tok-bi">${esc(ident)}</span>`;
        else out += `<span class="tok-id">${esc(ident)}</span>`;
      } else if (op) {
        out += `<span class="tok-op">${esc(op)}</span>`;
      } else {
        out += esc(full);
      }
      last = re.lastIndex;
    }
    if (last < line.length) out += esc(line.slice(last));
    return out || ' ';
  }

  function highlightBashLine(line) {
    if (/^\s*#/.test(line)) return `<span class="tok-com">${esc(line)}</span>`;
    const re = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(https?:\/\/[^\s"']+)|(\s--?[A-Za-z0-9-]+)|(\b(?:pip3?|python3?|git|export|cd|mkdir|source|uvicorn)\b)|(\$[A-Za-z_]\w*)/g;
    let out = '';
    let last = 0;
    let m;
    while ((m = re.exec(line)) !== null) {
      if (m.index > last) out += esc(line.slice(last, m.index));
      const [full, str, url, flag, cmd, env] = m;
      if (str) out += `<span class="tok-str">${esc(str)}</span>`;
      else if (url) out += `<span class="tok-str">${esc(url)}</span>`;
      else if (flag) out += `<span class="tok-num">${esc(flag)}</span>`;
      else if (cmd) out += `<span class="tok-kw">${esc(cmd)}</span>`;
      else if (env) out += `<span class="tok-arg">${esc(env)}</span>`;
      else out += esc(full);
      last = re.lastIndex;
    }
    if (last < line.length) out += esc(line.slice(last));
    return out || ' ';
  }

  window.rubixoHighlight = function (codeEl, rawText, lang) {
    if (!codeEl) return;
    const text = (rawText !== undefined ? rawText : codeEl.textContent || '')
      .replace(/\r\n/g, '\n')
      .replace(/^\n/, '')
      .replace(/\n$/, '');
    const isBash = lang === 'bash' || /^\s*(#.*\n)?\s*(pip3?|python3?|git|export)\b/.test(text);
    const lines = text.split('\n');
    codeEl.innerHTML = lines
      .map((ln, i) => {
        const colored = isBash ? highlightBashLine(ln) : highlightPythonLine(ln);
        return `<span class="code-line"><span class="ln">${i + 1}</span><span class="lc">${colored}</span></span>`;
      })
      .join('');
    codeEl.dataset.raw = text;
  };

  function highlightAllStatic() {
    document.querySelectorAll('pre code:not(#wb-code)').forEach((el) => {
      if (el.dataset.highlighted === '1') return;
      window.rubixoHighlight(el, el.textContent, el.dataset.lang || 'python');
      el.dataset.highlighted = '1';
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', highlightAllStatic);
  } else {
    highlightAllStatic();
  }
})();
