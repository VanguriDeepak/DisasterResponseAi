/**
 * app.js  –  Shared utilities for DisasterResponse AI frontend
 */

const API_BASE = 'http://localhost:8000';

// ── API helper ────────────────────────────────────────────────────────────
async function apiFetch(path, options = {}) {
  try {
    const resp = await fetch(API_BASE + path, {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      ...options,
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => null);
      const msg = err?.detail || `HTTP ${resp.status}`;
      showToast(msg, 'error');
      return null;
    }
    if (resp.status === 204) return true;
    return await resp.json();
  } catch (e) {
    showToast('Cannot reach backend. Is the server running?', 'error');
    return null;
  }
}

// ── Toast notifications ──────────────────────────────────────────────────
function showToast(msg, type = 'success', duration = 4000) {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const el = document.createElement('div');
  el.className = `toast ${type === 'error' ? 'error' : type === 'warn' ? 'warn' : ''}`;
  const icon = type === 'error' ? 'fa-circle-xmark' : type === 'warn' ? 'fa-triangle-exclamation' : 'fa-circle-check';
  const color = type === 'error' ? 'var(--accent)' : type === 'warn' ? 'var(--accent-warn)' : 'var(--accent-ok)';
  el.innerHTML = `<i class="fa-solid ${icon}" style="color:${color};margin-right:8px"></i>${escHtml(msg)}`;
  container.appendChild(el);
  setTimeout(() => el.remove(), duration);
}

// ── HTML escape ───────────────────────────────────────────────────────────
function escHtml(str) {
  if (str == null) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Type icon ─────────────────────────────────────────────────────────────
function typeIcon(type) {
  const icons = {
    flood: '🌊', earthquake: '🌍', fire: '🔥',
    hurricane: '🌀', landslide: '⛰️', tsunami: '🌊', other: '⚠️',
  };
  return icons[type] || '⚠️';
}

// ── Badge HTML ────────────────────────────────────────────────────────────
function badge(value, prefix = '') {
  return `<span class="badge badge-${prefix}${value}">${value}</span>`;
}

// ── Format datetime ──────────────────────────────────────────────────────
function fmtDate(iso) {
  if (!iso) return '–';
  const d = new Date(iso);
  return d.toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

// ── Debounce ─────────────────────────────────────────────────────────────
function debounce(fn, ms = 300) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

// ── Form ↔ JSON helper ───────────────────────────────────────────────────
function formToJson(form) {
  const fd = new FormData(form);
  const obj = {};
  fd.forEach((v, k) => {
    if (v === '') return;
    const num = Number(v);
    obj[k] = Number.isFinite(num) && v.trim() !== '' && !isNaN(num) ? num : v;
  });
  return obj;
}
