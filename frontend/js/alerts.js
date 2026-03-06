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
    const totalSms = alerts.reduce((sum, a) => sum + (a.sms_recipients || 0), 0);
    document.getElementById('total-sms').textContent = totalSms;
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
          : '<span style="color:var(--text-muted)"><i class="fa-solid fa-clock"></i> Stub</span>'}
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

  // Parse comma-separated phone numbers
  const phones = (form.elements['phone_numbers']?.value || '')
    .split(',')
    .map(p => p.trim())
    .filter(Boolean);

  const body = {
    title:            raw.title,
    message:          raw.message,
    severity:         raw.severity || 'info',
    area_description: raw.area_description,
    incident_id:      raw.incident_id || null,
    phone_numbers:    phones,
  };

  const result = await apiFetch('/api/alerts/', { method: 'POST', body: JSON.stringify(body) });
  if (result) {
    const smsMsg = result.sms_sent
      ? `Alert sent! SMS dispatched to ${result.sms_recipients} recipient(s).`
      : `Alert created. (SMS stub mode – configure Twilio to send real SMS)`;
    showToast(smsMsg, result.sms_sent ? 'success' : 'warn');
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
