import React, { useState, useEffect } from 'react';
import { DataHealthStatus } from '../types/integration';
import { fetchSystemHealth } from '../api/services/healthService';
import { Activity, CheckCircle2, AlertTriangle, Radio, Server, Database, Cpu } from 'lucide-react';

export const SystemHealthPage: React.FC = () => {
  const [healthList, setHealthList] = useState<DataHealthStatus[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadHealth();
  }, []);

  const loadHealth = async () => {
    try {
      setLoading(true);
      const data = await fetchSystemHealth();
      setHealthList(data);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch system health status');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-3">
        <Activity className="w-10 h-10 text-cyan-400 animate-spin mx-auto" />
        <p className="text-sm font-semibold">Polling System Health &amp; Subsystem Endpoints...</p>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex justify-between items-center border-b border-[#203a5e] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <Activity className="w-7 h-7 text-emerald-400" />
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-100 uppercase tracking-tight">
              System &amp; Data Pipeline Health
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time Subsystem Latency, Feed Freshness, and Stream Health Audit
          </p>
        </div>

        <button
          onClick={loadHealth}
          className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-lg border border-slate-700 transition"
        >
          Refresh Health Status
        </button>
      </div>

      {error ? (
        <div className="p-6 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-200 text-xs">
          {error}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {healthList.map((item, idx) => (
            <div key={idx} className="bg-[#091e36] p-4 rounded-xl border border-[#203a5e] space-y-3">
              <div className="flex justify-between items-start">
                <span className="font-bold text-slate-200 text-sm">{item.component}</span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-extrabold uppercase border ${
                  item.status === 'HEALTHY' 
                    ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' 
                    : item.status === 'DEGRADED' 
                    ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                    : 'bg-rose-500/20 text-rose-300 border-rose-500/40'
                }`}>
                  {item.status}
                </span>
              </div>

              <div className="text-xs space-y-1 text-slate-400 font-mono">
                <div className="flex justify-between">
                  <span>Latency:</span>
                  <span className="text-slate-200 font-bold">{item.latencyMs} ms</span>
                </div>
                <div className="flex justify-between">
                  <span>Last Sync:</span>
                  <span className="text-slate-300">{new Date(item.lastSuccessfulSync).toLocaleTimeString()}</span>
                </div>
                <div className="flex justify-between">
                  <span>Stale Records:</span>
                  <span className={item.staleRecordCount > 0 ? 'text-amber-400 font-bold' : 'text-slate-400'}>
                    {item.staleRecordCount}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Active Alerts:</span>
                  <span className={item.activeAlerts > 0 ? 'text-rose-400 font-bold' : 'text-slate-400'}>
                    {item.activeAlerts}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
