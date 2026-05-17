import React, { useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Marker, Popup, Polygon, GeoJSON, useMapEvents } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix for default marker icons in leaflet with react
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

// Custom icon for safe zones
const safeZoneIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const DisasterMap = ({ events, safeZones }) => {
  const [userRoute, setUserRoute] = useState(null);
  const [userPos, setUserPos] = useState(null);
  const [isRouting, setIsRouting] = useState(false);

  // Center map on the first event or default to US
  const center = events.length > 0 ? [events[0].latitude, events[0].longitude] : [39.8283, -98.5795];

  // Map Click Handler Component
  const MapEvents = () => {
    useMapEvents({
      click: async (e) => {
        const { lat, lng } = e.latlng;
        setUserPos([lat, lng]);
        setIsRouting(true);
        setUserRoute(null);

        try {
          const res = await fetch(`${API_BASE_URL}/api/route`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ start_lat: lat, start_lon: lng })
          });
          const data = await res.json();
          if (data && data.geometry) {
            setUserRoute(data);
          }
        } catch (error) {
          console.error("Routing error:", error);
        } finally {
          setIsRouting(false);
        }
      }
    });
    return null;
  };

  return (
    <div className="flex-1 h-full relative z-0">
      {isRouting && (
        <div className="absolute top-4 right-4 bg-dark-panel/90 backdrop-blur-md text-white p-4 rounded-xl shadow-2xl z-[1000] border border-dark-border">
          Calculating safe route...
        </div>
      )}
      
      {userRoute && !isRouting && (
        <div className="absolute top-4 right-4 bg-dark-panel/90 backdrop-blur-md text-white p-5 rounded-xl shadow-2xl z-[1000] border border-dark-border w-72 animate-fade-in">
          <div className="flex items-center justify-between border-b border-dark-border pb-2.5 mb-3">
            <h3 className="font-bold text-xs tracking-wider uppercase text-brand-muted">Evacuation Route</h3>
            {userRoute.is_safe ? (
              <span className="bg-green-500/10 text-brand-safe text-xs px-2.5 py-0.5 rounded-full border border-green-500/20 font-semibold uppercase">
                Secure
              </span>
            ) : (
              <span className="bg-red-500/10 text-brand-alert text-xs px-2.5 py-0.5 rounded-full border border-red-500/20 font-semibold uppercase">
                At Risk
              </span>
            )}
          </div>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-[10px] text-brand-muted uppercase tracking-wider">Distance</p>
              <p className="text-2xl font-black text-white mt-0.5">
                {userRoute.distance_km} <span className="text-xs font-normal text-brand-muted">km</span>
              </p>
            </div>
            <div>
              <p className="text-[10px] text-brand-muted uppercase tracking-wider">Est. Time</p>
              <p className="text-2xl font-black text-white mt-0.5">
                {userRoute.duration_minutes} <span className="text-xs font-normal text-brand-muted">min</span>
              </p>
            </div>
          </div>
          
          {userRoute.intersected && (
            <div className="mt-3 bg-blue-500/10 border border-blue-500/20 text-[11px] text-blue-400 p-2.5 rounded-lg leading-relaxed">
              ⚡ <strong>Bypass Route active:</strong> Original trajectory intersected an active disaster radius. Rerouted.
            </div>
          )}
        </div>
      )}

      <MapContainer 
        center={center} 
        zoom={4} 
        style={{ height: '100%', width: '100%' }}
        zoomControl={false}
      >
        <MapEvents />
        {/* Dark theme map tiles */}
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
        />

        {/* Render Earthquake Events */}
        {events.map((event) => (
          <CircleMarker
            key={event.id}
            center={[event.latitude, event.longitude]}
            radius={Math.max(event.magnitude * 2, 5)}
            fillColor="#ef4444"
            color="#b91c1c"
            weight={1}
            opacity={1}
            fillOpacity={0.6}
          >
            <Popup className="dark-popup">
              <div className="font-sans">
                <h3 className="font-bold text-brand-alert border-b border-dark-border pb-1 mb-2">Earthquake Alert</h3>
                <p className="text-sm my-1"><strong>Magnitude:</strong> {event.magnitude}</p>
                <p className="text-sm my-1"><strong>Location:</strong> {event.location_description}</p>
                <p className="text-xs text-brand-muted mt-2">{new Date(event.timestamp).toLocaleString()}</p>
              </div>
            </Popup>
          </CircleMarker>
        ))}

        {/* Render Safe Zones */}
        {safeZones.map((zone) => {
          // Create a simple polygon around the safe zone for visual effect
          const offset = 0.5;
          const bounds = [
            [zone.latitude - offset, zone.longitude - offset],
            [zone.latitude + offset, zone.longitude - offset],
            [zone.latitude + offset, zone.longitude + offset],
            [zone.latitude - offset, zone.longitude + offset]
          ];
          
          return (
            <React.Fragment key={zone.id}>
              <Polygon positions={bounds} pathOptions={{ color: '#22c55e', fillColor: '#22c55e', fillOpacity: 0.2, weight: 1 }} />
              <Marker position={[zone.latitude, zone.longitude]} icon={safeZoneIcon}>
                <Popup>
                  <div className="font-sans">
                    <h3 className="font-bold text-brand-safe border-b border-dark-border pb-1 mb-2">Designated Safe Zone</h3>
                    <p className="text-sm my-1"><strong>Lat:</strong> {zone.latitude.toFixed(4)}</p>
                    <p className="text-sm my-1"><strong>Lon:</strong> {zone.longitude.toFixed(4)}</p>
                    <p className="text-xs text-brand-muted mt-2">Calculated: {new Date(zone.calculated_at).toLocaleString()}</p>
                  </div>
                </Popup>
              </Marker>
            </React.Fragment>
          );
        })}

        {/* Render User Location */}
        {userPos && (
          <Marker position={userPos}>
            <Popup>
              <div className="font-sans font-bold">Your Location</div>
            </Popup>
          </Marker>
        )}

        {/* Render Safe Route */}
        {userRoute && userRoute.geometry && (
          <GeoJSON 
            key={JSON.stringify(userRoute.geometry)} // Force re-render on new route
            data={userRoute.geometry} 
            style={{
              color: '#3b82f6', // blue-500
              weight: 5,
              opacity: 0.8,
              lineCap: 'round',
              lineJoin: 'round',
              dashArray: userRoute.intersected ? '10, 10' : null // Dashed if it had to avoid
            }} 
          />
        )}
      </MapContainer>
    </div>
  );
};

export default DisasterMap;
