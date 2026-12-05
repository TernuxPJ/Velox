'use strict';

(() => {
  if (window.location.pathname.endsWith('/index.html')) {
    const clean = window.location.pathname.replace(/\/index\.html$/, '/') + window.location.search + window.location.hash;
    window.history.replaceState(null, '', clean);
  }

  let toastEl = null;
  let toastTimer = null;
  window.vxToast = function (msg) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'vx-toast';
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2000);
  };

  // Scroll progress bar
  const bar = document.querySelector('.scroll-progress');
  if (bar) {
    let ticking = false;
    const update = () => {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = h > 0 ? Math.min(1, Math.max(0, window.scrollY / h)) : 0;
      bar.style.transform = `scaleX(${ratio})`;
      ticking = false;
    };
    window.addEventListener('scroll', () => {
      if (!ticking) {
        ticking = true;
        requestAnimationFrame(update);
      }
    }, { passive: true });
    update();
  }

  // Mobile Menu Drawer
  const menuBtn = document.querySelector('.menu-toggle');
  const drawer = document.querySelector('.mobile-drawer');
  if (menuBtn && drawer) {
    menuBtn.addEventListener('click', () => {
      const open = drawer.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // Pure Fade-In / Fade-Out on viewport intersection (zero movement)
  const reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && reveals.length) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        entry.target.classList.toggle('in', entry.isIntersecting);
      });
    }, { threshold: 0.05 });
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('in'));
  }

  // Copy buttons
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-copy]');
    if (!btn) return;
    let text = btn.getAttribute('data-copy');
    if (!text) {
      const box = btn.closest('.code-box, .ex-card, .mod-card');
      const codeEl = box?.querySelector('pre code');
      text = codeEl?.dataset.raw || codeEl?.textContent || '';
    }
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      window.vxToast('Copied to clipboard');
    } catch {
      window.vxToast('Copy failed');
    }
  });

  // Docs pill active state on scroll
  const docNavLinks = document.querySelectorAll('.docs-nav-pills a[href^="#"]');
  if (docNavLinks.length && 'IntersectionObserver' in window) {
    const sections = Array.from(docNavLinks)
      .map((a) => document.querySelector(a.getAttribute('href')))
      .filter(Boolean);
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = '#' + entry.target.id;
          docNavLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === id));
        }
      });
    }, { rootMargin: '-18% 0px -65% 0px' });
    sections.forEach((s) => spy.observe(s));
  }
})();
