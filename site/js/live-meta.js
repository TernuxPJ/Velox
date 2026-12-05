"use strict";
(() => {
  const OWNER = "TernuxPJ";
  const REPO = "Velox";

  function applyVersion(ver) {
    if (!ver) return;
    const clean = ver.replace(/^v/i, "");
    const shortV = "v" + clean;
    document.querySelectorAll("[data-live-version]").forEach((el) => {
      el.textContent = shortV;
    });
    if (document.title.includes("Velox")) {
      document.title = `Velox ${shortV} — Unified WSGI & ASGI Python Web Framework`;
    }
  }

  async function syncLiveMeta() {
    // 1. Detect live version & requires-python from pyproject.toml
    try {
      const tomlRes = await fetch(`https://raw.githubusercontent.com/${OWNER}/${REPO}/main/pyproject.toml`, { cache: "no-cache" });
      if (tomlRes.ok) {
        const toml = await tomlRes.text();
        const vm = toml.match(/^\s*version\s*=\s*"([^"]+)"/m);
        if (vm) applyVersion(vm[1]);
        const pm = toml.match(/^\s*requires-python\s*=\s*"([^"]+)"/m);
        if (pm) {
          document.querySelectorAll("[data-live-python]").forEach((el) => {
            el.textContent = `Python ${pm[1].replace(">=", "")}+`;
          });
        }
      }
    } catch (_) {}

    // 2. Detect live GitHub repo stats (stars, license, last push)
    try {
      const repoRes = await fetch(`https://api.github.com/repos/${OWNER}/${REPO}`);
      if (repoRes.ok) {
        const info = await repoRes.json();
        const starsEl = document.getElementById("live-stars");
        if (starsEl && typeof info.stargazers_count === "number") {
          starsEl.textContent = `${info.stargazers_count} stars`;
        }
        const updEl = document.getElementById("live-updated");
        if (updEl && info.pushed_at) {
          updEl.textContent = `Updated ${info.pushed_at.slice(0, 10)}`;
        }
      }
    } catch (_) {}

    // 3. Prefer latest GitHub release tag if published
    try {
      const relRes = await fetch(`https://api.github.com/repos/${OWNER}/${REPO}/releases/latest`);
      if (relRes.ok) {
        const rel = await relRes.json();
        if (rel && rel.tag_name) applyVersion(rel.tag_name);
      }
    } catch (_) {}
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", syncLiveMeta);
  } else {
    syncLiveMeta();
  }
})();
