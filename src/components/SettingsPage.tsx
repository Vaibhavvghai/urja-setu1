import React, { useState } from 'react';
import { ThreatLevel } from '../types';
import { 
  Settings, 
  ShieldAlert, 
  Database, 
  Key, 
  Radio, 
  RefreshCw, 
  FileText, 
  CheckCircle2, 
  Cpu
} from 'lucide-react';

interface SettingsPageProps {
  threatLevel: ThreatLevel;
  onSetThreatLevel: (level: ThreatLevel) => void;
  reserveDays: number;
  onSetReserveDays: (days: number) => void;
  onResetSystem: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  threatLevel,
  onSetThreatLevel,
  reserveDays,
  onSetReserveDays,
  onResetSystem
}) => {
  const [apiKeyStatus, setApiKeyStatus] = useState<string>('GEMINI_API_KEY Configured via Environment');
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);

  const handleSaveSettings = () => {
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2000);
  };

  return (
    <div className="max-w-5xl mx-auto space-y-4 md:space-y-5">
      {/* Header */}
        <div className="flex justify-between items-end border-b border-[#45464d] pb-4">
          <div>
            <div className="flex items-center gap-3">
              <Settings className="w-6 h-6 text-[#bec6e0]" />
              <h1 className="font-extrabold text-2xl text-[#bec6e0] tracking-tight uppercase">
                System Settings &amp; Cryptographic Audit Logs
              </h1>
            </div>
            <p className="font-mono text-xs text-[#c6c6cd] mt-1 uppercase tracking-wider">
              Threat level manual overrides, satellite telemetry calibration, and audit history
            </p>
          </div>
        </div>

        {/* Threat Level & Reserve Overrides Card */}
        <div className="bg-[#0d1c2d] border border-[#45464d] p-5 rounded space-y-4 font-mono text-xs">
          <div className="flex items-center gap-2 text-[#bec6e0] font-bold uppercase border-b border-[#45464d] pb-2">
            <ShieldAlert className="w-4 h-4" />
            <span>Threat Level &amp; Onshore Reserve Overrides</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-[#c6c6cd] mb-1">National Threat Level Status</label>
              <div className="flex gap-2">
                {(['LEVEL 1', 'LEVEL 2', 'LEVEL 3', 'CRITICAL'] as ThreatLevel[]).map((lvl) => (
                  <button
                    key={lvl}
                    onClick={() => onSetThreatLevel(lvl)}
                    className={`flex-1 py-2 text-[10px] font-bold rounded border transition-colors ${
                      threatLevel === lvl 
                        ? 'bg-[#bec6e0] text-[#283044] border-[#bec6e0]' 
                        : 'bg-[#051424] text-[#c6c6cd] border-[#45464d] hover:border-[#bec6e0]'
                    }`}
                  >
                    {lvl}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-[#c6c6cd] mb-1">Baseline Strategic Reserve Days ({reserveDays} Days)</label>
              <input 
                type="range"
                min="3"
                max="30"
                value={reserveDays}
                onChange={(e) => onSetReserveDays(Number(e.target.value))}
                className="w-full accent-[#bec6e0] cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-[#c6c6cd] pt-1">
                <span>3 Days (Critical)</span>
                <span>15 Days (Nominal)</span>
                <span>30 Days (Maximum)</span>
              </div>
            </div>
          </div>
        </div>

        {/* API Credentials & Encryption Status */}
        <div className="bg-[#0d1c2d] border border-[#45464d] p-5 rounded space-y-4 font-mono text-xs">
          <div className="flex items-center gap-2 text-[#bec6e0] font-bold uppercase border-b border-[#45464d] pb-2">
            <Key className="w-4 h-4" />
            <span>Cryptographic Key Management</span>
          </div>

          <div className="p-3 bg-[#051424] border border-[#45464d] rounded space-y-1">
            <div className="text-[#c6c6cd] text-[11px]">Server-Side Gemini AI Integration:</div>
            <div className="text-[#bec6e0] font-bold text-xs">{apiKeyStatus}</div>
            <div className="text-[10px] text-[#c6c6cd]">
              * Keys managed via environment variables. Zero client-side API key exposure.
            </div>
          </div>
        </div>

        {/* System Reset & Action Buttons */}
        <div className="flex flex-col sm:flex-row justify-between items-center gap-4 pt-4 border-t border-[#45464d]">
          <button
            onClick={onResetSystem}
            className="px-4 py-2.5 bg-[#93000a]/30 border border-[#ffb4ab] text-[#ffb4ab] hover:bg-[#93000a]/50 font-mono text-xs font-bold uppercase rounded flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Reset System Simulation State</span>
          </button>

          <div className="flex items-center gap-3">
            {savedSuccess && (
              <span className="text-[#bec6e0] font-mono text-xs flex items-center gap-1">
                <CheckCircle2 className="w-4 h-4" /> Saved!
              </span>
            )}
            <button
              onClick={handleSaveSettings}
              className="px-6 py-2.5 bg-[#bec6e0] text-[#283044] hover:bg-[#d5e3fd] font-mono text-xs font-bold uppercase rounded"
            >
              Save Configuration
            </button>
          </div>
        </div>
    </div>
  );
};
