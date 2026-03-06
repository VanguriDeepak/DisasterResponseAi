/**
 * evacuation.js  –  Evacuation routes page logic
 */

let _allRoutes = [];

async function loadRoutes() {
  const data = await apiFetch('/api/evacuation/');
  if (!data) return;
  _allRoutes = data;
  renderRoutes(data);
  renderRouteLines(data);
}

function renderRoutes(data) {
  const tbody = document.getElementById('routes-tbody');
  if (!data.length) {
    tbody.innerHTML = `<tr><td colspan="8"><div class="empty-state"><i class="fa-solid fa-route"></i><p>No evacuation routes found</p></div></td></tr>`;
    return;
  }
  tbody.innerHTML = data.map(rt => `
    <tr>
      <td>${rt.id}</td>
      <td style="font-weight:500">${escHtml(rt.name)}</td>
      <td style="font-size:.78rem">${escHtml(rt.origin_name || `${rt.origin_lat}, ${rt.origin_lng}`)}</td>
      <td style="font-size:.78rem">${escHtml(rt.dest_name || `${rt.dest_lat}, ${rt.dest_lng}`)}</td>
      <td>${rt.distance_km ? rt.distance_km + ' km' : '–'}</td>
      <td>${rt.est_time_min ? rt.est_time_min + ' min' : '–'}</td>
      <td>${badge(rt.status)}</td>
      <td>
        <div style="display:flex;gap:6px">
          <button class="btn btn-ghost btn-sm" onclick="flyTo(${rt.origin_lat},${rt.origin_lng})"><i class="fa-solid fa-map-pin"></i></button>
          <button class="btn btn-warning btn-sm" onclick="toggleRouteStatus(${rt.id},'${rt.status}')"><i class="fa-solid fa-toggle-on"></i></button>
          <button class="btn btn-ghost btn-sm" onclick="deleteRoute(${rt.id})"><i class="fa-solid fa-trash" style="color:var(--accent)"></i></button>
        </div>
      </td>
    </tr>
  `).join('');
}

function renderRouteLines(data) {
  if (typeof _layers === 'undefined') return;
  _layers.routes.clearLayers();
  data.forEach(rt => {
    const color = rt.status === 'open' ? '#58a6ff' : rt.status === 'congested' ? '#d29922' : '#f85149';
    if (rt.route_geojson) {
      try {
        const geo = JSON.parse(rt.route_geojson);
        const coords = geo.coordinates.map(([lng, lat]) => [lat, lng]);
        const pl = L.polyline(coords, { color, weight: 4, opacity: .85 });
        pl.bindPopup(`<b>${escHtml(rt.name)}</b><br/>${rt.distance_km||'?'} km · ${rt.est_time_min||'?'} min<br/>Status: ${rt.status}`);
        _layers.routes.addLayer(pl);
        return;
      } catch {}
    }
    const line = L.polyline([[rt.origin_lat, rt.origin_lng],[rt.dest_lat, rt.dest_lng]], { color, weight: 3, dashArray: '8,6' });
    line.bindPopup(`<b>${escHtml(rt.name)}</b>`);
    _layers.routes.addLayer(line);
  });
}

function filterRoutes() {
  const status = document.getElementById('evac-filter-status').value;
  const filtered = _allRoutes.filter(r => !status || r.status === status);
  renderRoutes(filtered);
}

function openRouteModal() {
  document.getElementById('route-form').reset();
  document.getElementById('route-modal').classList.add('open');
}

async function submitRoute(e) {
  e.preventDefault();
  const body = formToJson(e.target);
  if (!body.incident_id) delete body.incident_id;
  showToast('Computing optimal route via OSRM…', 'info');
  const result = await apiFetch('/api/evacuation/', { method: 'POST', body: JSON.stringify(body) });
  if (result) {
    showToast(`Route "${result.name}" added — ${result.distance_km} km, ~${result.est_time_min} min`);
    document.getElementById('route-modal').classList.remove('open');
    loadRoutes();
  }
}

async function toggleRouteStatus(id, current) {
  const next = current === 'open' ? 'congested' : current === 'congested' ? 'closed' : 'open';
  const ok = await apiFetch(`/api/evacuation/${id}`, { method: 'PUT', body: JSON.stringify({ status: next }) });
  if (ok) { showToast(`Route status → ${next}`); loadRoutes(); }
}

async function deleteRoute(id) {
  if (!confirm('Delete this route?')) return;
  const ok = await apiFetch(`/api/evacuation/${id}`, { method: 'DELETE' });
  if (ok) { showToast('Route deleted.', 'warn'); loadRoutes(); }
}

async function optimizeRoute() {
  const olat = parseFloat(document.getElementById('opt-olat').value);
  const olng = parseFloat(document.getElementById('opt-olng').value);
  const dlat = parseFloat(document.getElementById('opt-dlat').value);
  const dlng = parseFloat(document.getElementById('opt-dlng').value);
  if ([olat,olng,dlat,dlng].some(isNaN)) { showToast('Fill in all four coordinates.', 'warn'); return; }

  showToast('Fetching route from OSRM…', 'info');
  const data = await apiFetch(`/api/evacuation/optimize?origin_lat=${olat}&origin_lng=${olng}&dest_lat=${dlat}&dest_lng=${dlng}`);
  if (!data) return;

  document.getElementById('opt-dist').textContent = data.distance_km;
  document.getElementById('opt-time').textContent = data.est_time_min;
  document.getElementById('opt-src').textContent  = data.source || '–';
  document.getElementById('optimize-result').style.display = 'block';
  showToast(`Route: ${data.distance_km} km, ~${data.est_time_min} min (${data.source})`);

  // Draw on map
  if (data.route_geojson && typeof _layers !== 'undefined') {
    try {
      const geo = JSON.parse(data.route_geojson);
      const coords = geo.coordinates.map(([lng, lat]) => [lat, lng]);
      _layers.routes.clearLayers();
      const pl = L.polyline(coords, { color: '#58a6ff', weight: 5 });
      _layers.routes.addLayer(pl);
      if (getMap()) getMap().fitBounds(pl.getBounds());
    } catch {}
  }
}

async function geocodeAddr() {
  const addr = document.getElementById('geo-input').value.trim();
  if (!addr) return;
  const data = await apiFetch(`/api/geocode?address=${encodeURIComponent(addr)}`);
  const el = document.getElementById('geo-result');
  if (!data || data.error) { el.textContent = 'Not found.'; return; }
  el.innerHTML = `<b>${escHtml(data.display_name)}</b><br/>
    Lat: <code>${data.latitude}</code>, Lng: <code>${data.longitude}</code><br/>
    <button class="btn btn-ghost btn-sm" style="margin-top:6px" onclick="flyTo(${data.latitude},${data.longitude});document.getElementById('opt-olat').value=${data.latitude};document.getElementById('opt-olng').value=${data.longitude}">
      <i class="fa-solid fa-crosshairs"></i> Use as Origin
    </button>`;
}
