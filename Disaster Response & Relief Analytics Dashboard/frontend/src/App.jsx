import React, { useState, useEffect } from 'react'
import Sidebar from './components/Sidebar'
import DisasterMap from './components/DisasterMap'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function App() {
  const [events, setEvents] = useState([])
  const [safeZones, setSafeZones] = useState([])
  const [stats, setStats] = useState(null)

  useEffect(() => {
    // Fetch data from FastAPI backend
    const fetchData = async () => {
      try {
        const [eventsRes, zonesRes, statsRes] = await Promise.all([
          fetch(`${API_BASE_URL}/api/events`),
          fetch(`${API_BASE_URL}/api/safe-zones`),
          fetch(`${API_BASE_URL}/api/stats`)
        ]);
        
        if (eventsRes.ok) setEvents(await eventsRes.json());
        if (zonesRes.ok) setSafeZones(await zonesRes.json());
        if (statsRes.ok) setStats(await statsRes.json());
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    };

    fetchData();
    // Optional: Set interval for live updates here
  }, []);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-dark-bg font-sans">
      <Sidebar stats={stats} safeZonesCount={safeZones.length} />
      <DisasterMap events={events} safeZones={safeZones} />
    </div>
  )
}

export default App
