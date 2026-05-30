/* ─── Auth Utility ─── */
function escapeHTML(str) {
  if (typeof str !== 'string') return str;
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#039;');
}

const Auth = {
  getSession() { return localStorage.getItem('proctor_session'); },
  getUser() { try { return JSON.parse(localStorage.getItem('proctor_user')); } catch { return null; } },
  save(session, user) {
    localStorage.setItem('proctor_session', session);
    localStorage.setItem('proctor_user', JSON.stringify(user));
  },
  clear() { localStorage.removeItem('proctor_session'); localStorage.removeItem('proctor_user'); },
  async check() {
    const sid = this.getSession();
    if (!sid) return null;
    try {
      const r = await fetch('/api/session', { headers: { 'X-Session-ID': sid } });
      if (!r.ok) { this.clear(); return null; }
      const d = await r.json();
      if (d.authenticated) { localStorage.setItem('proctor_user', JSON.stringify(d.user)); return d.user; }
      this.clear(); return null;
    } catch { return this.getUser(); }
  },
  requireAuth(role) {
    const user = this.getUser();
    if (!user) { window.location.href = '/login'; return; }
    if (role && user.role !== role) {
      window.location.href = user.role === 'admin' ? '/admin-dashboard' : '/dashboard';
    }
  },
  logout() {
    fetch('/api/logout', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session: this.getSession() })
    }).finally(() => { this.clear(); window.location.href = '/login'; });
  }
};

/* ─── Toast System ─── */
function showToast(message, type = 'info') {
  let c = document.querySelector('.toast-container');
  if (!c) { c = document.createElement('div'); c.className = 'toast-container'; document.body.appendChild(c); }
  const icons = { info: 'ℹ️', success: '✅', warning: '⚠️', danger: '🚨' };
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `<span>${icons[type] || '📢'}</span><span>${message}</span>`;
  c.appendChild(t);
  setTimeout(() => { t.style.opacity = '0'; t.style.transform = 'translateX(40px)'; setTimeout(() => t.remove(), 400); }, 4000);
}
