import React from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Activity, ShieldAlert, ShieldCheck } from 'lucide-react';

const Sidebar = ({ stats, safeZonesCount }) => {
  if (!stats) return <div className="w-80 bg-dark-panel p-6 border-r border-dark-border flex items-center justify-center text-brand-muted">Loading...</div>;

  return (
    <div className="w-80 h-full bg-dark-panel flex flex-col border-r border-dark-border shadow-2xl z-10 relative">
      <div className="p-6 border-b border-dark-border">
        <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
          <Activity className="text-brand-alert" />
          DisasterOps
        </h1>
        <p className="text-sm text-brand-muted mt-1">Live Analytics & Routing</p>
      </div>

      <div className="p-6 flex-1 flex flex-col gap-8 overflow-y-auto">
        {/* Active Alerts */}
        <div className="bg-dark-bg rounded-xl p-5 border border-dark-border shadow-inner">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-red-500/10 rounded-lg">
              <ShieldAlert className="text-brand-alert w-6 h-6" />
            </div>
            <h2 className="text-sm font-semibold text-brand-muted uppercase tracking-wider">Active Alerts</h2>
          </div>
          <div className="text-4xl font-bold text-white tracking-tighter">
            {stats.active_alerts}
          </div>
        </div>

        {/* Safe Zones */}
        <div className="bg-dark-bg rounded-xl p-5 border border-dark-border shadow-inner">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-green-500/10 rounded-lg">
              <ShieldCheck className="text-brand-safe w-6 h-6" />
            </div>
            <h2 className="text-sm font-semibold text-brand-muted uppercase tracking-wider">Safe Zones Est.</h2>
          </div>
          <div className="text-4xl font-bold text-white tracking-tighter">
            {safeZonesCount || 0}
          </div>
        </div>

        {/* Severity Chart */}
        <div className="flex-1 min-h-[250px]">
          <h2 className="text-sm font-semibold text-brand-muted uppercase tracking-wider mb-4">Severity Breakdown</h2>
          <div className="h-full w-full bg-dark-bg rounded-xl p-4 border border-dark-border shadow-inner">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.severity_breakdown} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip 
                  cursor={{fill: '#334155'}}
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }}
                />
                <Bar dataKey="count" fill="#ef4444" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      
      <div className="p-4 border-t border-dark-border text-xs text-center text-brand-muted">
        System Operational • Last Updated: Just now
      </div>
    </div>
  );
};

export default Sidebar;
