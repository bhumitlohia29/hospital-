// Leaflet emergency map: requests + live ambulance
(function () {
  const el = document.getElementById('map');
  if (!el || typeof L === 'undefined') return;
  const map = L.map('map').setView([22.7196, 75.8577], 13); // Indore default
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, attribution: '&copy; OpenStreetMap'}).addTo(map);
  const reqLayer = L.layerGroup().addTo(map);
  const ambLayer = L.layerGroup().addTo(map);

  async function loadRequests() {
    try {
      const r = await fetch('/api/emergency/requests/');
      const data = await r.json();
      reqLayer.clearLayers();
      (Array.isArray(data) ? data : data.results || []).slice(0, 100).forEach(q => {
        if (!q.location_lat) return;
        const color = q.priority === 'red' ? 'red' : q.priority === 'yellow' ? 'orange' : 'green';
        L.circleMarker([+q.location_lat, +q.location_lng], {radius: 9, color}).addTo(reqLayer)
          .bindPopup(`<b>${q.patient_name || 'Patient'}</b><br>Status: ${q.status}<br>Priority: ${q.priority}<br>${q.address || ''}`);
      });
    } catch (e) { console.warn('map load failed', e); }
  }
  loadRequests();
  setInterval(loadRequests, 15000);
})();
