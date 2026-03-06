/**
 * resources.js  –  Resource management page logic
 */

let _allResources = [];

async function loadResources() {
  const data = await apiFetch('/api/resources/');
  if (!data) return;
  _allResources = data;
  renderResources(data);
  renderResourceMarkers(data);
}

async function loadResourceSummary() {
  const data = await apiFetch('/api/resources/summary/by-type');
  if (!data) return;
  const container = document.getElementById('resource-summary');
  const typeColors = { medical:'red', food:'green', shelter:'blue', rescue:'amber', water:'blue', vehicle:'purple', personnel:'green', other:'amber' };
  const typeIcons  = { medical:'fa-kit-medical', food:'fa-utensils', shelter:'fa-house', rescue:'fa-person-running', water:'fa-droplet', vehicle:'fa-car', personnel:'fa-users', other:'fa-box' };
  container.innerHTML = Object.entries(data).map(([t, s]) => `
    <div class="stat-card">
      <div class="stat-icon ${typeColors[t]||'blue'}"><i class="fa-solid ${typeIcons[t]||'fa-box'}"></i></div>
      <div>
        <div class="stat-value">${s.available}</div>
        <div class="stat-label">${t} (${s.total} total)</div>
      </div>
    </div>
  `).join('');
}

function renderResources(data) {
  const tbody = document.getElementById('resources-tbody');
  if (!data.length) {
    tbody.innerHTML = `<tr><td colspan="8"><div class="empty-state"><i class="fa-solid fa-box-open"></i><p>No resources found</p></div></td></tr>`;
    return;
  }
  tbody.innerHTML = data.map(r => {
    const pct = r.total_quantity > 0 ? Math.round((r.avail_quantity / r.total_quantity) * 100) : 0;
    const barColor = pct > 60 ? 'var(--accent-ok)' : pct > 30 ? 'var(--accent-warn)' : 'var(--accent)';
    return `
    <tr>
      <td>${r.id}</td>
      <td style="font-weight:500">${escHtml(r.name)}</td>
      <td style="text-transform:capitalize">${escHtml(r.resource_type)}</td>
      <td>
        <div style="display:flex;align-items:center;gap:8px">
          <span style="font-weight:600">${r.avail_quantity}</span>/<span style="color:var(--text-muted)">${r.total_quantity}</span>
          <div style="width:60px;height:5px;background:rgba(255,255,255,.1);border-radius:3px">
            <div style="width:${pct}%;height:100%;background:${barColor};border-radius:3px"></div>
          </div>
        </div>
      </td>
      <td style="font-size:.75rem">${escHtml(r.location_name || `${r.latitude}, ${r.longitude}`)}</td>
      <td style="font-size:.75rem">${escHtml(r.contact_name||'–')}<br/><span style="color:var(--text-muted)">${escHtml(r.contact_phone||'')}</span></td>
      <td>${badge(r.status)}</td>
      <td>
        <div style="display:flex;gap:6px">
          <button class="btn btn-ghost btn-sm" title="View on map" onclick="flyTo(${r.latitude},${r.longitude})"><i class="fa-solid fa-map-pin"></i></button>
          <button class="btn btn-info btn-sm" title="Edit" onclick="openEditModal(${r.id})"><i class="fa-solid fa-pen"></i></button>
          <button class="btn btn-ghost btn-sm" title="Delete" onclick="deleteResource(${r.id})"><i class="fa-solid fa-trash" style="color:var(--accent)"></i></button>
        </div>
      </td>
    </tr>`;
  }).join('');
}

function renderResourceMarkers(data) {
  if (typeof _layers === 'undefined') return;
  _layers.resources.clearLayers();
  data.forEach(r => {
    const m = L.marker([r.latitude, r.longitude], { icon: resourceIcon });
    m.bindPopup(`<b>${escHtml(r.name)}</b><br/>Type: ${escHtml(r.resource_type)}<br/>Available: ${r.avail_quantity}/${r.total_quantity}`);
    _layers.resources.addLayer(m);
  });
}

function filterResources() {
  const search = document.getElementById('res-search').value.toLowerCase();
  const type   = document.getElementById('res-filter-type').value;
  const status = document.getElementById('res-filter-status').value;
  const filtered = _allResources.filter(r =>
    (!search || r.name.toLowerCase().includes(search)) &&
    (!type   || r.resource_type === type) &&
    (!status || r.status === status)
  );
  renderResources(filtered);
}

function openAddModal() {
  document.getElementById('resource-form').reset();
  document.getElementById('edit-resource-id').value = '';
  document.getElementById('modal-title-text').innerHTML = '<i class="fa-solid fa-plus"></i> Add Resource';
  document.getElementById('add-modal').classList.add('open');
}

function closeAddModal() {
  document.getElementById('add-modal').classList.remove('open');
}

function openEditModal(id) {
  const r = _allResources.find(x => x.id === id);
  if (!r) return;
  const form = document.getElementById('resource-form');
  form.reset();
  document.getElementById('edit-resource-id').value = id;
  document.getElementById('modal-title-text').innerHTML = '<i class="fa-solid fa-pen"></i> Edit Resource';

  // Fill form fields
  ['name','resource_type','total_quantity','avail_quantity','latitude','longitude','location_name','contact_name','contact_phone','status'].forEach(k => {
    const el = form.elements[k];
    if (el && r[k] != null) el.value = r[k];
  });
  document.getElementById('add-modal').classList.add('open');
}

async function submitResource(e) {
  e.preventDefault();
  const form = e.target;
  const body = formToJson(form);
  delete body[''];  // cleanup

  const editId = document.getElementById('edit-resource-id').value;
  let result;
  if (editId) {
    result = await apiFetch(`/api/resources/${editId}`, { method: 'PUT', body: JSON.stringify(body) });
  } else {
    result = await apiFetch('/api/resources/', { method: 'POST', body: JSON.stringify(body) });
  }
  if (result) {
    showToast(editId ? 'Resource updated.' : 'Resource added.');
    closeAddModal();
    loadResources();
    loadResourceSummary();
  }
}

async function deleteResource(id) {
  if (!confirm('Delete this resource?')) return;
  const ok = await apiFetch(`/api/resources/${id}`, { method: 'DELETE' });
  if (ok) { showToast('Resource deleted.', 'warn'); loadResources(); loadResourceSummary(); }
}
