/**
 * map.js  –  Leaflet map utilities for DisasterResponse AI
 */

let _map = null;
const _layers = { incidents: L.layerGroup(), resources: L.layerGroup(), routes: L.layerGroup(), gdacs: L.layerGroup() };

// Icon factories
const incidentIcon = (severity) => {
  const color = severity >= 7 ? '#f85149' : severity >= 4 ? '#d29922' : '#3fb950';
  return L.divIcon({
    html: `<div style="background:${color};width:16px;height:16px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 6px ${color}88"></div>`,
    iconSize: [16, 16], iconAnchor: [8, 8], className: '',
  });
};
const resourceIcon = L.divIcon({
  html: `<div style="background:#3fb950;width:14px;height:14px;border-radius:3px;border:2px solid #fff"></div>`,
  iconSize: [14, 14], iconAnchor: [7, 7], className: '',
});
const gdacsIcon = L.divIcon({
  html: `<div style="background:#bc8cff;width:14px;height:14px;border-radius:50%;border:2px solid #fff"></div>`,
  iconSize: [14, 14], iconAnchor: [7, 7], className: '',
});

function initMap(containerId, lat = 17.385, lng = 78.4867, zoom = 11) {
  if (_map) { _map.remove(); _map = null; }

  _map = L.map(containerId, { zoomControl: true }).setView([lat, lng], zoom);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    maxZoom: 19,
  }).addTo(_map);

  // Add all layer groups
  Object.values(_layers).forEach(lg => lg.addTo(_map));
  return _map;
}

function getMap() { return _map; }

function mapLayerToggle(name) {
  if (!_map) return;
  const lg = _layers[name];
  if (!lg) return;
  if (_map.hasLayer(lg)) _map.removeLayer(lg);
  else                   _map.addLayer(lg);
}

async function loadMapData() {
  const data = await apiFetch('/api/map-data');
  if (!data) return;

  // Clear layers
  Object.values(_layers).forEach(lg => lg.clearLayers());

  // Incidents
  (data.incidents || []).forEach(inc => {
    const m = L.marker([inc.lat, inc.lng], { icon: incidentIcon(inc.severity) });
    m.bindPopup(`
      <b>${escHtml(inc.title)}</b><br/>
      Type: ${escHtml(inc.type)} | Severity: <b>${inc.severity}</b><br/>
      Status: ${escHtml(inc.status)}<br/>
      <small>${escHtml(inc.location_name || '')}</small>
    `);
    _layers.incidents.addLayer(m);
  });

  // Resources
  (data.resources || []).forEach(res => {
    const m = L.marker([res.lat, res.lng], { icon: resourceIcon });
    m.bindPopup(`
      <b>${escHtml(res.name)}</b><br/>
      Type: ${escHtml(res.type)}<br/>
      Available: <b>${res.avail}</b> / ${res.total}<br/>
      Status: ${escHtml(res.status)}<br/>
      <small>${escHtml(res.location_name || '')}</small>
    `);
    _layers.resources.addLayer(m);
  });

  // Routes
  (data.evacuation_routes || []).forEach(rt => {
    const color = rt.status === 'open' ? '#58a6ff' : rt.status === 'congested' ? '#d29922' : '#f85149';

    if (rt.route_geojson) {
      try {
        const geo = JSON.parse(rt.route_geojson);
        const coords = geo.coordinates.map(([lng, lat]) => [lat, lng]);
        const pl = L.polyline(coords, { color, weight: 4, opacity: .8 });
        pl.bindPopup(`<b>${escHtml(rt.name)}</b><br/>${rt.distance_km} km · ${rt.est_time_min} min`);
        _layers.routes.addLayer(pl);
        return;
      } catch {}
    }
    // Fallback straight line
    const line = L.polyline(
      [[rt.origin_lat, rt.origin_lng], [rt.dest_lat, rt.dest_lng]],
      { color, weight: 3, dashArray: '8,6', opacity: .75 }
    );
    line.bindPopup(`<b>${escHtml(rt.name)}</b>`);
    _layers.routes.addLayer(line);
  });
}

function addRouteToMap(route) {
  if (!_map) return;
  const color = route.status === 'open' ? '#58a6ff' : '#d29922';
  if (route.route_geojson) {
    try {
      const geo = JSON.parse(route.route_geojson);
      const coords = geo.coordinates.map(([lng, lat]) => [lat, lng]);
      const pl = L.polyline(coords, { color, weight: 4 });
      pl.bindPopup(`<b>${escHtml(route.name)}</b><br/>${route.distance_km} km · ${route.est_time_min} min`);
      _layers.routes.addLayer(pl);
    } catch {}
  }
}

function flyTo(lat, lng, zoom = 14) {
  if (_map) _map.flyTo([lat, lng], zoom, { duration: 1.2 });
}
