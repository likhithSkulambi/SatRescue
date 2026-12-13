import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { Globe, Layers, WifiOff } from "lucide-react";
import { StatusBadge } from "./StatusBadge";

function getSubscriberColor(sub) {
  if (sub.emergency_status === "SOS Active" || sub.communication_status === "Failed") {
    return "#ef4444"; // Red: Emergency SOS / Failed
  }
  if (sub.communication_status === "Out of Coverage" || sub.communication_status === "No Gateway") {
    return "#64748b"; // Grey: No coverage / No gateway
  }
  if (sub.communication_status === "Marginal") {
    return "#f59e0b"; // Yellow/Amber: Marginal
  }
  return "#10b981"; // Green: Reliable
}

/** Interactive Leaflet + OSM Map with Offline Local Vector Map Fallback for Karnataka & India. */
export function CoverageMapView({
  snapshot,
  heightClass = "h-[460px]",
  allowMapClickRegister = false,
  onMapPickLocation,
  onSelectSubscriber,
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layerGroupRef = useRef(null);
  const [offlineMode, setOfflineMode] = useState(false);
  const [tileErrorCount, setTileErrorCount] = useState(0);
  const [selectedSub, setSelectedSub] = useState(null);
  const [registerMode, setRegisterMode] = useState(false);

  // Initialize Leaflet map when not in offlineMode
  useEffect(() => {
    if (offlineMode || !mapContainerRef.current) return;
    if (typeof navigator !== "undefined" && /jsdom/i.test(navigator.userAgent)) {
      setOfflineMode(true);
      return;
    }

    let map;
    try {
      map = L.map(mapContainerRef.current, {
        center: [13.15, 76.2],
        zoom: 7,
        zoomControl: true,
      });
      mapInstanceRef.current = map;

      const tiles = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 18,
      });
      tiles.on("tileerror", () => {
        setTileErrorCount((c) => c + 1);
      });
      tiles.addTo(map);

      const group = L.layerGroup().addTo(map);
      layerGroupRef.current = group;
    } catch {
      setOfflineMode(true);
      return;
    }

    return () => {
      try {
        map?.remove();
      } catch {
        // ignore cleanup error
      }
      mapInstanceRef.current = null;
      layerGroupRef.current = null;
    };
  }, [offlineMode]);

  // Bind map click for subscriber registration
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || offlineMode) return;
    const handler = (e) => {
      if (allowMapClickRegister && registerMode && onMapPickLocation) {
        onMapPickLocation({
          latitude: Number(e.latlng.lat.toFixed(5)),
          longitude: Number(e.latlng.lng.toFixed(5)),
        });
        setRegisterMode(false);
      }
    };
    map.on("click", handler);
    return () => map.off("click", handler);
  }, [allowMapClickRegister, registerMode, onMapPickLocation, offlineMode]);

  // Render markers & overlays into Leaflet layer group
  useEffect(() => {
    const group = layerGroupRef.current;
    if (!group || !snapshot || offlineMode || !mapInstanceRef.current) return;
    group.clearLayers();

    const { satellite, footprint, disaster, gateways = [], subscribers = [], rescue_teams = [] } = snapshot;

    // 1. Satellite coverage footprint polygon (computed from Earth geometry & min elevation)
    if (footprint?.polygon?.length) {
      L.polygon(footprint.polygon, {
        color: "#06b6d4",
        weight: 2,
        dashArray: "6 4",
        fillColor: "#06b6d4",
        fillOpacity: 0.08,
      })
        .bindTooltip(
          `Satellite Footprint (~${footprint.surface_radius_km} km surface radius, E_min=${satellite?.min_elevation_deg}°)`
        )
        .addTo(group);
    }

    // 2. Disaster-affected zone & terrestrial outage circle
    if (disaster) {
      L.circle([disaster.center_latitude, disaster.center_longitude], {
        radius: disaster.affected_radius_km * 1000,
        color: "#ef4444",
        weight: 2,
        fillColor: "#ef4444",
        fillOpacity: 0.14,
      })
        .bindTooltip(
          `Disaster Zone: ${disaster.name} (${disaster.severity}) | Terrestrial Outage: ${disaster.terrestrial_outage_pct}%`
        )
        .addTo(group);
    }

    // 3. Satellite Sub-Satellite Position + Communication Links to visible subscribers
    if (satellite) {
      subscribers.forEach((sub) => {
        if (sub.communication_status === "Reliable" || sub.communication_status === "Marginal") {
          L.polyline(
            [
              [sub.latitude, sub.longitude],
              [satellite.latitude_deg, satellite.longitude_deg],
            ],
            {
              color: sub.communication_status === "Reliable" ? "#10b981" : "#f59e0b",
              weight: 1.3,
              opacity: 0.55,
              dashArray: "4 4",
            }
          ).addTo(group);
        }
      });

      L.circleMarker([satellite.latitude_deg, satellite.longitude_deg], {
        radius: 10,
        color: "#22d3ee",
        weight: 3,
        fillColor: "#0891b2",
        fillOpacity: 0.9,
      })
        .bindTooltip(
          `<b>${satellite.name}</b> (${satellite.orbit_type})<br/>Alt: ${satellite.altitude_km} km | Sub-point: ${satellite.latitude_deg.toFixed(2)}°, ${satellite.longitude_deg.toFixed(2)}°`
        )
        .addTo(group);
    }

    // 4. Ground Gateways (Square/Diamond style via circleMarker with distinct cyan/indigo border)
    gateways.forEach((gw) => {
      L.circleMarker([gw.latitude, gw.longitude], {
        radius: 8,
        color: gw.is_operational ? "#38bdf8" : "#f43f5e",
        weight: 3,
        fillColor: gw.is_operational ? "#0284c7" : "#9f1239",
        fillOpacity: 0.9,
      })
        .bindTooltip(
          `<b>Gateway ${gw.gateway_code}</b>: ${gw.name}<br/>Status: ${gw.is_operational ? "Operational" : "Offline"}`
        )
        .addTo(group);
    });

    // 5. Rescue Teams
    rescue_teams.forEach((team) => {
      L.circleMarker([team.latitude, team.longitude], {
        radius: 7,
        color: "#a855f7",
        weight: 2,
        fillColor: team.availability === "Available" ? "#9333ea" : "#6b21a8",
        fillOpacity: 0.85,
      })
        .bindTooltip(
          `<b>Rescue Team ${team.team_code}</b>: ${team.name}<br/>Base: ${team.base_location} | ${team.availability}`
        )
        .addTo(group);
    });

    // 6. Subscribers (Green / Yellow / Red / Grey)
    subscribers.forEach((sub) => {
      const color = getSubscriberColor(sub);
      const marker = L.circleMarker([sub.latitude, sub.longitude], {
        radius: sub.emergency_status === "SOS Active" ? 9 : 7,
        color: "#ffffff",
        weight: 1.5,
        fillColor: color,
        fillOpacity: 0.95,
      });

      marker.on("click", () => {
        setSelectedSub(sub);
        if (onSelectSubscriber) onSelectSubscriber(sub);
      });
      marker.bindTooltip(`${sub.subscriber_code}: ${sub.name} (${sub.communication_status})`);
      marker.addTo(group);
    });
  }, [snapshot, offlineMode, onSelectSubscriber]);

  // Offline SVG coordinate projector centered around India/Karnataka (or wider if GEO/Edge)
  const renderOfflineSvg = () => {
    if (!snapshot) return null;
    const { satellite, disaster, gateways = [], subscribers = [], rescue_teams = [] } = snapshot;
    const minLon = 68, maxLon = 92, minLat = 7, maxLat = 36;
    const W = 720, H = 440;
    const proj = (lat, lon) => ({
      x: ((lon - minLon) / (maxLon - minLon)) * (W - 60) + 30,
      y: H - (((lat - minLat) / (maxLat - minLat)) * (H - 50) + 25),
    });

    const handleSvgClick = (e) => {
      if (!(allowMapClickRegister && registerMode && onMapPickLocation)) return;
      const rect = e.currentTarget.getBoundingClientRect();
      const px = ((e.clientX - rect.left) / rect.width) * W;
      const py = ((e.clientY - rect.top) / rect.height) * H;
      const lon = ((px - 30) / (W - 60)) * (maxLon - minLon) + minLon;
      const lat = ((H - py - 25) / (H - 50)) * (maxLat - minLat) + minLat;
      onMapPickLocation({ latitude: Number(lat.toFixed(5)), longitude: Number(lon.toFixed(5)) });
      setRegisterMode(false);
    };

    const satPt = satellite ? proj(satellite.latitude_deg, satellite.longitude_deg) : null;

    return (
      <svg
        viewBox={`0 0 ${W} ${H}`}
        onClick={handleSvgClick}
        className={`w-full ${heightClass} bg-navy-950 rounded-lg border border-navy-700 ${
          registerMode ? "cursor-crosshair" : ""
        }`}
      >
        {/* Graticule grid */}
        {[10, 15, 20, 25, 30].map((lat) => {
          const p = proj(lat, minLon);
          return (
            <g key={`lat-${lat}`}>
              <line x1={30} y1={p.y} x2={W - 30} y2={p.y} stroke="#1b365a" strokeDasharray="3 3" />
              <text x={6} y={p.y + 4} fill="#64748b" fontSize="10">{lat}°N</text>
            </g>
          );
        })}
        {[72, 76, 80, 84, 88].map((lon) => {
          const p = proj(minLat, lon);
          return (
            <g key={`lon-${lon}`}>
              <line x1={p.x} y1={20} x2={p.x} y2={H - 25} stroke="#1b365a" strokeDasharray="3 3" />
              <text x={p.x - 10} y={H - 8} fill="#64748b" fontSize="10">{lon}°E</text>
            </g>
          );
        })}

        {/* Approximate Karnataka region highlight box */}
        {(() => {
          const nw = proj(18.4, 74.0);
          const se = proj(11.6, 78.6);
          return (
            <rect
              x={nw.x}
              y={nw.y}
              width={se.x - nw.x}
              height={se.y - nw.y}
              fill="rgba(6,182,212,0.06)"
              stroke="#0e7490"
              strokeWidth="1"
              rx="6"
            />
          );
        })()}
        <text x={proj(17.8, 74.3).x} y={proj(17.8, 74.3).y} fill="#22d3ee" fontSize="11" fontWeight="600">
          Karnataka Ops Region (Offline Vector Fallback)
        </text>

        {/* Footprint polygon projected */}
        {snapshot.footprint?.polygon?.length > 0 && (
          <polygon
            points={snapshot.footprint.polygon
              .map(([la, lo]) => {
                const pt = proj(la, lo);
                return `${pt.x},${pt.y}`;
              })
              .join(" ")}
            fill="rgba(6,182,212,0.08)"
            stroke="#06b6d4"
            strokeDasharray="5 4"
            strokeWidth="1.5"
          />
        )}

        {/* Disaster Circle */}
        {disaster &&
          (() => {
            const c = proj(disaster.center_latitude, disaster.center_longitude);
            const rPx = Math.max(18, (disaster.affected_radius_km / 111.0) * ((H - 50) / (maxLat - minLat)));
            return (
              <circle cx={c.x} cy={c.y} r={rPx} fill="rgba(239,68,68,0.16)" stroke="#ef4444" strokeWidth="1.5" />
            );
          })()}

        {/* Active links */}
        {satPt &&
          subscribers
            .filter((s) => s.communication_status === "Reliable" || s.communication_status === "Marginal")
            .map((s) => {
              const sp = proj(s.latitude, s.longitude);
              return (
                <line
                  key={`lnk-${s.id}`}
                  x1={sp.x}
                  y1={sp.y}
                  x2={satPt.x}
                  y2={satPt.y}
                  stroke={s.communication_status === "Reliable" ? "#10b981" : "#f59e0b"}
                  strokeDasharray="3 3"
                  strokeOpacity="0.65"
                />
              );
            })}

        {/* Gateways */}
        {gateways.map((gw) => {
          const p = proj(gw.latitude, gw.longitude);
          return (
            <rect
              key={`gw-${gw.id}`}
              x={p.x - 5}
              y={p.y - 5}
              width={10}
              height={10}
              fill={gw.is_operational ? "#0284c7" : "#be123c"}
              stroke="#fff"
              strokeWidth="1"
            />
          );
        })}

        {/* Rescue Teams */}
        {rescue_teams.map((tm) => {
          const p = proj(tm.latitude, tm.longitude);
          return (
            <polygon
              key={`tm-${tm.id}`}
              points={`${p.x},${p.y - 6} ${p.x + 6},${p.y + 5} ${p.x - 6},${p.y + 5}`}
              fill="#a855f7"
              stroke="#fff"
              strokeWidth="1"
            />
          );
        })}

        {/* Subscribers */}
        {subscribers.map((sub) => {
          const p = proj(sub.latitude, sub.longitude);
          const color = getSubscriberColor(sub);
          return (
            <g key={`sub-${sub.id}`} className="cursor-pointer" onClick={() => setSelectedSub(sub)}>
              <circle cx={p.x} cy={p.y} r={6} fill={color} stroke="#ffffff" strokeWidth="1.5" />
              <text x={p.x + 8} y={p.y + 3} fill="#cbd5e1" fontSize="9">
                {sub.subscriber_code}
              </text>
            </g>
          );
        })}

        {/* Satellite */}
        {satPt && (
          <g>
            <circle cx={satPt.x} cy={satPt.y} r={8} fill="#06b6d4" stroke="#ffffff" strokeWidth="2" />
            <text x={satPt.x + 11} y={satPt.y + 4} fill="#67e8f9" fontSize="10" fontWeight="700">
              {satellite.name}
            </text>
          </g>
        )}
      </svg>
    );
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> Reliable
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> Marginal
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> Emergency SOS / Failed
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-slate-500" /> Out of Coverage / No GW
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-sky-500" /> Gateway
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-purple-500" /> Rescue Team
          </span>
        </div>

        <div className="flex items-center gap-2">
          {allowMapClickRegister && (
            <button
              type="button"
              onClick={() => setRegisterMode((r) => !r)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border ${
                registerMode
                  ? "bg-cyan-500 text-white border-cyan-400"
                  : "border-slate-300 dark:border-navy-700 hover:bg-slate-100 dark:hover:bg-navy-800"
              }`}
            >
              {registerMode ? "Click Map Now to Pick Coordinates..." : "+ Register via Map Click"}
            </button>
          )}
          <button
            type="button"
            onClick={() => setOfflineMode((o) => !o)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border border-slate-300 dark:border-navy-700 hover:bg-slate-100 dark:hover:bg-navy-800"
          >
            {offlineMode ? <Globe className="w-3.5 h-3.5 text-cyan-400" /> : <Layers className="w-3.5 h-3.5" />}
            {offlineMode ? "Use Leaflet OSM Tiles" : "Offline Vector Map"}
          </button>
        </div>
      </div>

      {tileErrorCount > 3 && !offlineMode && (
        <div className="px-3 py-2 rounded-lg bg-amber-500/15 border border-amber-500/30 text-xs flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 text-amber-300">
            <WifiOff className="w-3.5 h-3.5" /> OpenStreetMap tiles appear unreachable offline. Switch to Local Vector Fallback for full clarity.
          </span>
          <button
            type="button"
            onClick={() => setOfflineMode(true)}
            className="px-2.5 py-1 rounded bg-amber-500 text-navy-950 font-semibold"
          >
            Switch to Vector Map
          </button>
        </div>
      )}

      <div className="relative">
        {offlineMode ? (
          renderOfflineSvg()
        ) : (
          <div
            ref={mapContainerRef}
            className={`w-full ${heightClass} rounded-xl border border-slate-200 dark:border-navy-700 overflow-hidden ${
              registerMode ? "cursor-crosshair" : ""
            }`}
          />
        )}

        {/* Selected Subscriber Inspector Card */}
        {selectedSub && (
          <div className="mt-3 p-4 rounded-xl border border-cyan-500/40 bg-white dark:bg-navy-900 shadow-lg">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs text-cyan-500 font-semibold">{selectedSub.subscriber_code}</span>
                  <h4 className="font-semibold text-sm">{selectedSub.name}</h4>
                  <StatusBadge value={selectedSub.communication_status} />
                  {selectedSub.emergency_priority !== "None" && <StatusBadge value={selectedSub.emergency_priority} />}
                </div>
                <div className="mt-2 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Coordinates:</span>{" "}
                    <span className="font-mono">{selectedSub.latitude.toFixed(4)}°, {selectedSub.longitude.toFixed(4)}°</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Elevation:</span>{" "}
                    <span className="font-mono">{selectedSub.elevation_angle_deg?.toFixed(1) ?? "—"}°</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Received Power:</span>{" "}
                    <span className="font-mono">{selectedSub.received_power_dbw?.toFixed(2) ?? "—"} dBW</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Link Margin:</span>{" "}
                    <span className="font-mono">{selectedSub.link_margin_db?.toFixed(2) ?? "—"} dB</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Visibility:</span>{" "}
                    <span>{selectedSub.communication_status !== "Out of Coverage" ? "Visible" : "Below Horizon"}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Location State:</span>{" "}
                    <span className="capitalize">{selectedSub.location_status.replace("_", " ")}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Last Update:</span>{" "}
                    <span>{new Date(selectedSub.last_location_update).toLocaleTimeString()}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 dark:text-slate-400">Emergency:</span>{" "}
                    <span>{selectedSub.emergency_status}</span>
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelectedSub(null)}
                className="text-xs text-slate-400 hover:text-white"
              >
                Close
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
