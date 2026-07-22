import React, { useState, useEffect } from 'react';
import { NewsItem, FuelType, ThreatLevel } from '../types';
import { IntelligenceSignal, ProvenanceRecord } from '../types/integration';
import { fetchPipelineAlerts } from '../api/services/intelligenceService';
import { ProvenanceDrawer } from './common/ProvenanceDrawer';
import { DataModeBadge, ConfidenceBadge } from './common/StatusBadges';
import { 
  Newspaper, 
  Radio, 
  AlertTriangle, 
  Flame, 
  Pin, 
  Search, 
  Clock, 
  MapPin, 
  Plus, 
  Filter, 
  RefreshCw,
  ExternalLink,
  ShieldAlert,
  Globe,
  HelpCircle,
  Activity
} from 'lucide-react';

interface NewsFeedPageProps {
  newsItems: NewsItem[];
  setNewsItems: React.Dispatch<React.SetStateAction<NewsItem[]>>;
  currentFuel: FuelType;
  onSelectFuel: (fuel: FuelType) => void;
  threatLevel: ThreatLevel;
  onNavigateToVessel?: (vesselId: string) => void;
}

export const NewsFeedPage: React.FC<NewsFeedPageProps> = ({
  newsItems,
  setNewsItems,
  currentFuel,
  onSelectFuel,
  threatLevel,
}) => {
  const [liveSignals, setLiveSignals] = useState<IntelligenceSignal[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');
  const [selectedUrgency, setSelectedUrgency] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [activeProvenance, setActiveProvenance] = useState<ProvenanceRecord | null>(null);

  useEffect(() => {
    loadAlerts();
  }, []);

  const loadAlerts = async () => {
    try {
      setLoading(true);
      const alerts = await fetchPipelineAlerts(3);
      setLiveSignals(alerts);
    } catch (err) {
      console.error('Failed to load P3 pipeline alerts:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-[#203a5e] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <Radio className="w-7 h-7 text-cyan-400 animate-pulse" />
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-100 uppercase tracking-tight">
              Live News &amp; Geopolitical Intelligence Feed
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Authoritative Feed • Connected to P3 Ingestion Pipeline (<span className="font-mono text-cyan-300">VITE_ALERTS_BASE</span>) with Failover Protection
          </p>
        </div>

        <button
          onClick={loadAlerts}
          className="px-3.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-lg border border-slate-700 transition flex items-center gap-1.5"
        >
          <RefreshCw className={`w-4 h-4 text-cyan-400 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh Live Alerts</span>
        </button>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-col sm:flex-row justify-between items-center gap-3 bg-[#091e36] p-3 rounded-xl border border-[#203a5e] text-xs">
        <div className="flex items-center gap-2 w-full sm:w-auto">
          <Search className="w-4 h-4 text-slate-400 shrink-0" />
          <input
            type="text"
            placeholder="Search alerts by keyword or chokepoint..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="bg-[#051424] border border-[#203a5e] rounded px-3 py-1.5 text-white w-full sm:w-64"
          />
        </div>

        <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
          <span className="text-slate-400 font-semibold uppercase text-[10px]">Filter Urgency:</span>
          <select
            value={selectedUrgency}
            onChange={e => setSelectedUrgency(e.target.value)}
            className="bg-[#051424] border border-[#203a5e] rounded px-2.5 py-1 text-white font-mono"
          >
            <option value="ALL">ALL URGENCY</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
          </select>
        </div>
      </div>

      {/* Live Signals Grid */}
      {loading ? (
        <div className="p-12 text-center text-slate-400 space-y-3">
          <Radio className="w-10 h-10 text-cyan-400 animate-spin mx-auto" />
          <p className="text-sm font-semibold">Polling Live P3 News-Intelligence Pipeline...</p>
        </div>
      ) : liveSignals.length === 0 ? (
        <div className="p-8 text-center bg-[#091e36] border border-[#203a5e] rounded-xl text-slate-400 text-xs">
          No active news alerts meeting severity threshold.
        </div>
      ) : (
        <div className="space-y-4">
          {liveSignals
            .filter(sig => {
              const matchesSearch = searchQuery === '' || 
                sig.title.toLowerCase().includes(searchQuery.toLowerCase()) || 
                sig.summary.toLowerCase().includes(searchQuery.toLowerCase());
              const matchesUrgency = selectedUrgency === 'ALL' || sig.urgency === selectedUrgency;
              return matchesSearch && matchesUrgency;
            })
            .map(sig => (
              <div key={sig.id} className="bg-[#091e36] p-5 rounded-xl border border-[#203a5e] hover:border-cyan-500/40 transition space-y-3">
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
                  <div className="flex items-center gap-2.5">
                    <span className={`px-2.5 py-0.5 rounded text-[10px] font-extrabold uppercase border ${
                      sig.urgency === 'CRITICAL' 
                        ? 'bg-rose-600/20 text-rose-300 border-rose-500/40 animate-pulse' 
                        : sig.urgency === 'HIGH' 
                        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' 
                        : 'bg-blue-500/20 text-blue-300 border-blue-500/40'
                    }`}>
                      {sig.urgency}
                    </span>
                    <span className="text-xs font-bold text-cyan-300 font-mono">{sig.source}</span>
                  </div>

                  <div className="flex items-center gap-3 text-xs">
                    <span className="text-slate-400 flex items-center gap-1 font-mono">
                      <Clock className="w-3.5 h-3.5" />
                      {new Date(sig.timestamp).toLocaleTimeString()}
                    </span>
                    <button
                      onClick={() => setActiveProvenance(sig.provenance)}
                      className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded border border-slate-700 flex items-center gap-1"
                    >
                      <HelpCircle className="w-3.5 h-3.5 text-cyan-400" />
                      <span>Provenance</span>
                    </button>
                  </div>
                </div>

                <div>
                  <h3 className="text-base font-bold text-white tracking-tight">{sig.title}</h3>
                  <p className="text-xs text-slate-300 mt-1 leading-relaxed">{sig.summary}</p>
                </div>

                <div className="pt-2 border-t border-[#1b3454] flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 text-xs text-slate-400">
                  <span className="font-semibold text-emerald-400 font-mono">{sig.impactSummary}</span>
                  {sig.location && (
                    <span className="flex items-center gap-1 text-slate-400">
                      <MapPin className="w-3.5 h-3.5 text-rose-400" />
                      <span>{sig.location}</span>
                    </span>
                  )}
                </div>
              </div>
            ))}
        </div>
      )}

      {/* Provenance Drawer */}
      <ProvenanceDrawer
        provenance={activeProvenance}
        isOpen={Boolean(activeProvenance)}
        onClose={() => setActiveProvenance(null)}
      />
    </div>
  );
};
