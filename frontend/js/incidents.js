/**
 * incidents.js  –  Incident page logic
 */

let _allIncidents = [];

async function loadIncidents() {
  const data = await apiFetch('/api/incidents/');
  if (!data) return;
  _allIncidents = data;
  renderTable(data);
  // Put markers on map
  await loadMapData();
}

function renderTable(data) {
  const tbody = document.getElementById('incidents-tbody');
  if (!data.length) {
    tbody.innerHTML = `<tr><td colspan="9"><div class="empty-state"><i class="fa-solid fa-check-circle"></i><p>No incidents found</p></div></td></tr>`;
    return;
  }
  tbody.innerHTML = data.map(inc => `
    <tr>
      <td>${inc.id}</td>
      <td style="max-width:200px">
        <div style="font-weight:500">${escHtml(inc.title)}</div>
        <div style="font-size:.72rem;color:var(--text-muted)">${escHtml(inc.location_name || '')}</div>
      </td>
      <td>${typeIcon(inc.incident_type)} ${escHtml(inc.incident_type)}</td>
      <td>
        <span class="sev-${inc.severity}" style="font-weight:700;font-size:.95rem">${inc.severity}</span>
        <div style="width:60px;height:4px;background:rgba(255,255,255,.1);border-radius:2px;margin-top:3px">
          <div style="width:${inc.severity*10}%;height:100%;background:${inc.severity>=7?'var(--accent)':inc.severity>=4?'var(--accent-warn)':'var(--accent-ok)'};border-radius:2px"></div>
        </div>
      </td>
      <td style="font-size:.75rem">${escHtml(inc.location_name || `${inc.latitude}, ${inc.longitude}`)}</td>
      <td>${badge(inc.status)}</td>
      <td style="font-size:.78rem">${escHtml(inc.reported_by || '–')}</td>
      <td style="font-size:.75rem;color:var(--text-muted)">${fmtDate(inc.created_at)}</td>
      <td>
        <div style="display:flex;gap:6px">
          <button class="btn btn-ghost btn-sm" title="View on map" onclick="flyTo(${inc.latitude},${inc.longitude})"><i class="fa-solid fa-map-pin"></i></button>
          <button class="btn btn-info btn-sm" title="Resource suggestions" onclick="showAllocations(${inc.id})"><i class="fa-solid fa-boxes-stacked"></i></button>
          <button class="btn btn-warning btn-sm" title="Mark resolved" onclick="resolveIncident(${inc.id})"><i class="fa-solid fa-check"></i></button>
          <button class="btn btn-ghost btn-sm" title="Delete" onclick="deleteIncident(${inc.id})"><i class="fa-solid fa-trash" style="color:var(--accent)"></i></button>
        </div>
      </td>
    </tr>
  `).join('');
}

function filterTable() {
  const search = document.getElementById('search-input').value.toLowerCase();
  const status = document.getElementById('filter-status').value;
  const type   = document.getElementById('filter-type').value;
  const filtered = _allIncidents.filter(i =>
    (!search || i.title.toLowerCase().includes(search)) &&
    (!status || i.status === status) &&
    (!type   || i.incident_type === type)
  );
  renderTable(filtered);
}

function openReportModal() {
  document.getElementById('report-form').reset();
  document.getElementById('report-modal').classList.add('open');
}
function closeReportModal() {
  document.getElementById('report-modal').classList.remove('open');
}

async function submitIncident(e) {
  e.preventDefault();
  const form = e.target;
  const body = formToJson(form);
  // Parse phone_numbers if present (not on this form, but guard anyway)
  const result = await apiFetch('/api/incidents/', { method: 'POST', body: JSON.stringify(body) });
  if (result) {
    showToast(`Incident "${result.title}" reported successfully!`);
    closeReportModal();
    loadIncidents();
  }
}

async function resolveIncident(id) {
  const ok = await apiFetch(`/api/incidents/${id}`, {
    method: 'PUT',
    body: JSON.stringify({ status: 'resolved' }),
  });
  if (ok) { showToast('Incident marked as resolved.'); loadIncidents(); }
}

async function deleteIncident(id) {
  if (!confirm('Delete this incident?')) return;
  const ok = await apiFetch(`/api/incidents/${id}`, { method: 'DELETE' });
  if (ok) { showToast('Incident deleted.', 'warn'); loadIncidents(); }
}

async function showAllocations(id) {
  const modal = document.getElementById('alloc-modal');
  const body  = document.getElementById('alloc-body');
  modal.classList.add('open');
  body.innerHTML = '<span class="spinner"></span>';

  const data = await apiFetch(`/api/incidents/${id}/allocate`);
  if (!data || !data.allocation_plan) {
    body.innerHTML = '<p style="color:var(--text-muted)">No allocation suggestions available.</p>';
    return;
  }

  const plan = data.allocation_plan;
  const types = Object.keys(plan);
  if (!types.length) {
    body.innerHTML = '<p style="color:var(--text-muted)">No available resources nearby.</p>';
    return;
  }

  body.innerHTML = types.map(t => `
    <div style="margin-bottom:18px">
      <div style="font-weight:600;text-transform:capitalize;margin-bottom:8px;color:var(--accent-blue)">${t}</div>
      ${plan[t].map(r => `
        <div style="background:var(--bg-dark);border:1px solid var(--border);border-radius:6px;padding:10px 14px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center">
          <div>
            <div style="font-weight:500;font-size:.83rem">${escHtml(r.name)}</div>
            <div style="font-size:.72rem;color:var(--text-muted)">${escHtml(r.location_name||'')} · ${r.distance_km} km away · ${r.avail_quantity} available</div>
          </div>
          <div style="text-align:right">
            <div style="font-size:.75rem;color:var(--accent-ok)">Score: ${r.priority_score}</div>
            <button class="btn btn-success btn-sm" style="margin-top:4px" onclick="allocate(${id},${r.id})">
              <i class="fa-solid fa-arrow-right"></i> Allocate
            </button>
          </div>
        </div>
      `).join('')}
    </div>
  `).join('');
}

async function allocate(incidentId, resourceId) {
  const qty = parseInt(prompt('How many units to allocate?', '1'), 10);
  if (!qty || qty < 1) return;
  const ok = await apiFetch(`/api/incidents/${incidentId}/allocate`, {
    method: 'POST',
    body: JSON.stringify({ incident_id: incidentId, resource_id: resourceId, quantity: qty }),
  });
  if (ok) {
    showToast(`Allocated ${qty} unit(s) successfully.`);
    document.getElementById('alloc-modal').classList.remove('open');
    loadIncidents();
  }
}
