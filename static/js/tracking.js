// Flight Tracker dashboard.
//
// Single-page dashboard: sidebar list of tracked flights + Leaflet map.
// Tracked flights persist in localStorage; /?track=UA1234,UAL5678 deep
// links seed the list on load.
//
// All data-driven DOM content is built with createElement + textContent
// (never innerHTML with API data): OpenSky callsigns come from aircraft
// transponder data and are treated as untrusted input (issue #3). The
// one html: usage below (plane marker icon) interpolates only a numeric
// rotation value.

(function () {
    'use strict';

    var POLL_INTERVAL_MS = 5000;
    var STORAGE_KEY = 'flightTracker.flights';
    var TRAIL_MAX_POINTS = 60;
    var MAP_VIEW = [39.5, -98.35]; // continental US
    var MAP_ZOOM = 5;

    var form = document.getElementById('add-form');
    var input = document.getElementById('identifier-input');
    var listEl = document.getElementById('flight-list');
    var mapEl = document.getElementById('map');

    // ---- state ----
    var tracked = loadTracked();
    var entries = Object.create(null); // identifier -> entry
    var map = null;
    var fetching = false;
    var lastMarkerCount = -1;

    function loadTracked() {
        try {
            var raw = window.localStorage.getItem(STORAGE_KEY);
            var parsed = raw ? JSON.parse(raw) : [];
            if (!Array.isArray(parsed)) {
                return [];
            }
            return parsed.filter(function (item) {
                return typeof item === 'string' && item.length > 0;
            });
        } catch (err) {
            return [];
        }
    }

    function saveTracked() {
        try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify(tracked));
        } catch (err) {
            // storage full/blocked — keep running in-memory
        }
    }

    function normalizeIdentifier(value) {
        return String(value || '').trim().toUpperCase().replace(/[\s\-_]/g, '');
    }

    // ---- map ----
    function initMap() {
        if (!mapEl || typeof L === 'undefined') {
            return;
        }
        map = L.map(mapEl).setView(MAP_VIEW, MAP_ZOOM);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 18,
            attribution: '&copy; OpenStreetMap contributors'
        }).addTo(map);
    }

    function planeIcon(trackDeg) {
        var rotation = typeof trackDeg === 'number' && isFinite(trackDeg)
            ? Math.round(trackDeg)
            : 0;
        return L.divIcon({
            className: 'plane-marker',
            html: '<span style="display:inline-block;transform:rotate(' +
                rotation + 'deg)">&#9992;</span>',
            iconSize: [24, 24],
            iconAnchor: [12, 12]
        });
    }

    // ---- sidebar entries ----
    function ensureEntry(id) {
        if (entries[id]) {
            return entries[id];
        }
        var card = document.createElement('div');
        card.className = 'flight-card';

        var head = document.createElement('div');
        head.className = 'flight-card-head';
        var title = document.createElement('strong');
        title.textContent = id;
        var removeBtn = document.createElement('button');
        removeBtn.type = 'button';
        removeBtn.className = 'remove-btn';
        removeBtn.textContent = '\u00D7';
        removeBtn.setAttribute('aria-label', 'Remove ' + id);
        removeBtn.addEventListener('click', function () {
            removeFlight(id);
        });
        head.appendChild(title);
        head.appendChild(removeBtn);

        var status = document.createElement('p');
        status.className = 'flight-status';
        status.textContent = 'Waiting for data\u2026';

        var details = document.createElement('dl');
        details.className = 'flight-details';
        details.hidden = true;

        card.appendChild(head);
        card.appendChild(status);
        card.appendChild(details);
        if (listEl) {
            listEl.appendChild(card);
        }
        entries[id] = { card: card, status: status, details: details,
                        marker: null, trail: null, trailPoints: [] };
        return entries[id];
    }

    function setStatus(entry, text, isError) {
        entry.status.textContent = text;
        if (isError) {
            entry.status.classList.add('error');
        } else {
            entry.status.classList.remove('error');
        }
    }

    function setDetail(entry, term, value) {
        entry.details.hidden = false;
        var dt = document.createElement('dt');
        dt.textContent = term;
        var dd = document.createElement('dd');
        dd.textContent = value;
        entry.details.appendChild(dt);
        entry.details.appendChild(dd);
    }

    function removeFlight(id) {
        tracked = tracked.filter(function (item) {
            return item !== id;
        });
        saveTracked();
        var entry = entries[id];
        if (entry) {
            if (entry.marker && map) {
                map.removeLayer(entry.marker);
            }
            if (entry.trail && map) {
                map.removeLayer(entry.trail);
            }
            if (entry.card && entry.card.parentNode) {
                entry.card.parentNode.removeChild(entry.card);
            }
            delete entries[id];
        }
    }

    function addFlight(raw) {
        var id = normalizeIdentifier(raw);
        if (!id || entries[id]) {
            return;
        }
        tracked.push(id);
        saveTracked();
        ensureEntry(id);
    }

    // ---- rendering ----
    function renderMatches(id, matches) {
        var entry = ensureEntry(id);
        if (!matches || matches.length === 0) {
            setStatus(entry, 'No live aircraft found — may be on the ground or out of coverage.', false);
            entry.details.hidden = true;
            entry.details.textContent = '';
            return;
        }
        var best = matches[0];
        var summary = matches.length > 1
            ? 'Multiple matches — showing ' + (best.callsign || 'first') + '.'
            : 'Live';
        if (best.on_ground) {
            summary += ' \u2022 on ground';
        }
        setStatus(entry, summary, false);

        entry.details.textContent = '';
        entry.details.hidden = false;
        if (best.callsign) {
            setDetail(entry, 'Callsign', String(best.callsign));
        }
        if (typeof best.lat === 'number' && typeof best.lon === 'number') {
            setDetail(entry, 'Position',
                best.lat.toFixed(4) + ', ' + best.lon.toFixed(4));
            updateMapPosition(entry, best);
        }
        if (typeof best.altitude_m === 'number') {
            setDetail(entry, 'Altitude',
                Math.round(best.altitude_m * 3.28084).toLocaleString() + ' ft');
        }
        if (typeof best.velocity_ms === 'number') {
            setDetail(entry, 'Speed',
                Math.round(best.velocity_ms * 1.94384) + ' kt');
        }
        if (typeof best.true_track === 'number') {
            setDetail(entry, 'Track', Math.round(best.true_track) + '\u00B0');
        }
        if (typeof best.last_contact === 'number') {
            setDetail(entry, 'Last contact',
                new Date(best.last_contact * 1000).toLocaleTimeString());
        }
        if (best.icao24) {
            setDetail(entry, 'ICAO24', String(best.icao24));
        }
    }

    function updateMapPosition(entry, best) {
        if (!map) {
            return;
        }
        var pos = [best.lat, best.lon];
        if (entry.marker) {
            entry.marker.setLatLng(pos);
            entry.marker.setIcon(planeIcon(best.true_track));
        } else {
            entry.marker = L.marker(pos, { icon: planeIcon(best.true_track) })
                .addTo(map);
            entry.marker.bindPopup(function () {
                var span = document.createElement('span');
                span.textContent = String(entry.card.querySelector('strong').textContent);
                return span.outerHTML;
            });
        }
        // trail: keep last N points, draw dashed blue line
        entry.trailPoints.push(pos);
        if (entry.trailPoints.length > TRAIL_MAX_POINTS) {
            entry.trailPoints.shift();
        }
        if (entry.trail) {
            entry.trail.setLatLngs(entry.trailPoints);
        } else {
            entry.trail = L.polyline(entry.trailPoints, {
                color: '#2563eb',
                weight: 2,
                dashArray: '6 6',
                opacity: 0.8
            }).addTo(map);
        }
        var count = Object.keys(entries).length;
        if (count !== lastMarkerCount) {
            lastMarkerCount = count;
            fitToMarkers();
        }
    }

    function fitToMarkers() {
        if (!map) {
            return;
        }
        var bounds = null;
        Object.keys(entries).forEach(function (id) {
            var entry = entries[id];
            if (entry.marker) {
                var latlng = entry.marker.getLatLng();
                bounds = bounds ? bounds.extend(latlng) : L.latLngBounds([latlng]);
            }
        });
        if (bounds && bounds.isValid()) {
            map.fitBounds(bounds, { padding: [40, 40], maxZoom: 8 });
        }
    }

    function renderError(id, status, payload) {
        var entry = ensureEntry(id);
        var message = payload && payload.error ? String(payload.error) : '';
        if (status === 404) {
            setStatus(entry, 'No live aircraft found for ' + id +
                ' — may be on the ground or out of coverage.', false);
        } else if (status === 400 && message) {
            setStatus(entry, message, true);
        } else {
            setStatus(entry, 'Data source error (' + status +
                ') — retrying\u2026', true);
        }
    }

    // ---- polling ----
    function fetchOne(id) {
        return fetch('/api/flight/' + encodeURIComponent(id))
            .then(function (response) {
                return response.json().catch(function () {
                    return null;
                }).then(function (payload) {
                    return { status: response.status, payload: payload };
                });
            })
            .then(function (result) {
                if (result.status === 200) {
                    renderMatches(id, result.payload && result.payload.matches);
                } else {
                    renderError(id, result.status, result.payload);
                }
            })
            .catch(function () {
                var entry = ensureEntry(id);
                setStatus(entry, 'Network error — retrying\u2026', true);
            });
    }

    function poll() {
        if (fetching || tracked.length === 0) {
            return;
        }
        fetching = true;
        Promise.all(tracked.map(fetchOne)).finally(function () {
            fetching = false;
        });
    }

    // ---- boot ----
    initMap();
    if (form) {
        form.addEventListener('submit', function (event) {
            event.preventDefault();
            addFlight(input ? input.value : '');
            if (input) {
                input.value = '';
                input.focus();
            }
            poll();
        });
    }

    var params = new URLSearchParams(window.location.search);
    var urlTrack = params.get('track');
    if (urlTrack) {
        urlTrack.split(',').forEach(function (item) {
            addFlight(item);
        });
    }
    tracked.forEach(ensureEntry);
    poll();
    setInterval(poll, POLL_INTERVAL_MS);
})();