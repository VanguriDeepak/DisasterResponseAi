/**
 * alerts.js  –  Alerts page logic
 */

let _allAlerts = [];

async function loadAlerts() {
  const data = await apiFetch('/api/alerts/');
  if (!data) return;
  _allAlerts = data;
  renderAlerts(data);
}

async function loadAlertStats() {
  const dashboard = await apiFetch('/api/dashboard');
  if (!dashboard) return;
  document.getElementById('today-alerts').textContent = dashboard.alerts_today;

  const alerts = await apiFetch('/api/alerts/');
  if (alerts) {
    const totalNotified = alerts.reduce((sum, a) => sum + (a.sms_recipients || 0), 0);
    document.getElementById('total-sms').textContent = totalNotified;
  }
}

function renderAlerts(data) {
  const tbody = document.getElementById('alerts-tbody');
  if (!data.length) {
    tbody.innerHTML = `<tr><td colspan="8"><div class="empty-state"><i class="fa-solid fa-bell-slash"></i><p>No alerts yet</p></div></td></tr>`;
    return;
  }
  tbody.innerHTML = data.map(a => `
    <tr>
      <td>${a.id}</td>
      <td style="font-weight:500;max-width:220px">
        <div>${escHtml(a.title)}</div>
        <div style="font-size:.72rem;color:var(--text-muted);margin-top:2px">${escHtml(a.message.substring(0,80))}${a.message.length>80?'…':''}</div>
      </td>
      <td>${badge(a.severity)}</td>
      <td style="font-size:.78rem">${escHtml(a.area_description || '–')}</td>
      <td>
        ${a.sms_sent
          ? '<span style="color:var(--accent-ok)"><i class="fa-solid fa-check"></i> Sent</span>'
          : '<span style="color:var(--text-muted)"><i class="fa-solid fa-circle-info"></i> Stub</span>'}
      </td>
      <td style="font-weight:600">${a.sms_recipients}</td>
      <td style="font-size:.75rem;color:var(--text-muted)">${fmtDate(a.created_at)}</td>
      <td>
        <button class="btn btn-ghost btn-sm" onclick="deleteAlert(${a.id})"><i class="fa-solid fa-trash" style="color:var(--accent)"></i></button>
      </td>
    </tr>
  `).join('');
}

function filterAlerts() {
  const sev = document.getElementById('alert-filter-sev').value;
  renderAlerts(_allAlerts.filter(a => !sev || a.severity === sev));
}

async function submitQuickAlert(e) {
  e.preventDefault();
  const form = e.target;
  const raw  = formToJson(form);

  // Parse comma-separated email addresses
  const emails = (form.elements['emails']?.value || '')
    .split(',')
    .map(e => e.trim())
    .filter(Boolean);

  const body = {
    title:            raw.title,
    message:          raw.message,
    severity:         raw.severity || 'info',
    area_description: raw.area_description,
    incident_id:      raw.incident_id ? parseInt(raw.incident_id) : null,
    emails:           emails,
  };

  const result = await apiFetch('/api/alerts/', { method: 'POST', body: JSON.stringify(body) });
  if (result) {
    const msg = result.sms_sent
      ? `Alert broadcast! ${result.sms_recipients} recipient(s) notified via Email + ntfy.sh push.`
      : `Alert created. Configure SMTP_USER and NTFY_TOPIC in backend/.env to send real notifications.`;
    showToast(msg, result.sms_sent ? 'success' : 'warn');
    form.reset();
    loadAlerts();
    loadAlertStats();
  }
}

async function deleteAlert(id) {
  if (!confirm('Delete this alert?')) return;
  const ok = await apiFetch(`/api/alerts/${id}`, { method: 'DELETE' });
  if (ok) { showToast('Alert deleted.', 'warn'); loadAlerts(); loadAlertStats(); }
}

async function testNotification() {
  showToast('Sending test notification…', 'info');
  const result = await apiFetch('/api/alerts/test-notification', { method: 'POST' });
  if (result) {
    const ch = result.channels || {};
    const ntfyUrl = result.ntfy_url || 'https://ntfy.sh/';

    // Email status
    const emailStatus = !ch.email_configured
      ? 'not configured (set SMTP_USER + SMTP_PASSWORD in .env)'
      : ch.email_sent > 0 ? `${ch.email_sent} sent ✓` : 'send failed (check SMTP credentials)';

    // ntfy.sh status
    const ntfyStatus = !ch.ntfy_configured
      ? 'not configured (set NTFY_TOPIC in .env)'
      : ch.ntfy_sent ? 'sent ✓' : 'send failed (check network)';

    const allOk = ch.ntfy_sent;
    showToast(`Email: ${emailStatus}`, ch.email_sent > 0 ? 'success' : 'warn');
    showToast(`ntfy.sh: ${ntfyStatus}`, ch.ntfy_sent ? 'success' : 'warn');

    if (ch.ntfy_sent) window.open(ntfyUrl, '_blank');
  }
}
