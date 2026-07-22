import { apiClient } from '../client';
import { adaptIntelligenceSignal, adaptP3Alert } from '../adapters/intelligenceAdapter';
import { IntelligenceSignal } from '../../types/integration';

// ── P3 News-Intelligence Tunnel URLs (failover chain) ──────────────────────
// Tier 1: Primary Serveo tunnel
const P3_PRIMARY  = (import.meta as any).env?.VITE_ALERTS_BASE
  || 'https://78b9d879d0f82de4-103-212-156-68.serveousercontent.com';

// Tier 2: Backup localhost.run tunnel
const P3_BACKUP   = (import.meta as any).env?.VITE_ALERTS_BACKUP
  || 'https://5d35ca85f1d74e.lhr.life';

// Tier 3: Local server (our own Express server with the 33-event replay dataset)
const LOCAL_SERVER = window.location.origin;

// Tier 4: Falls through to P1 local intelligence / static mock
// ────────────────────────────────────────────────────────────────────────────

/** Try a single alerts URL with a timeout. */
async function tryAlertsEndpoint(
  baseUrl: string,
  minSeverity: number,
  label: string,
  timeoutMs = 4000
): Promise<IntelligenceSignal[] | null> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(
      `${baseUrl}/alerts?min_severity=${minSeverity}`,
      { signal: controller.signal, headers: { 'Accept': 'application/json' } }
    );
    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`${label} HTTP ${response.status}`);
    }

    const data = await response.json();
    const rawAlerts = Array.isArray(data) ? data : (data.alerts || []);
    if (rawAlerts.length === 0) {
      throw new Error(`${label} returned 0 alerts`);
    }
    console.log(`✅ P3 alerts loaded via ${label} — ${rawAlerts.length} events`);
    return rawAlerts.map(adaptP3Alert);
  } catch (err) {
    clearTimeout(timeoutId);
    console.warn(`⚠️  ${label} failed:`, err instanceof Error ? err.message : err);
    return null; // signal caller to try next tier
  }
}

/**
 * Fetch live crisis alerts from P3's news-intelligence pipeline.
 * Failover: P3 Primary Serveo → P3 Backup lhr.life → Local /alerts → P1/static mock.
 */
export async function fetchPipelineAlerts(minSeverity = 3): Promise<IntelligenceSignal[]> {
  // Tier 1 — Primary Serveo tunnel (P3's live server)
  const tier1 = await tryAlertsEndpoint(P3_PRIMARY, minSeverity, 'P3-Primary (Serveo)');
  if (tier1 !== null) return tier1;

  // Tier 2 — Backup localhost.run tunnel (P3's fallback)
  const tier2 = await tryAlertsEndpoint(P3_BACKUP, minSeverity, 'P3-Backup (lhr.life)');
  if (tier2 !== null) return tier2;

  // Tier 3 — Our own local Express server with the 33-event crisis replay dataset
  const tier3 = await tryAlertsEndpoint(LOCAL_SERVER, minSeverity, 'Local Server (33-event replay)', 2000);
  if (tier3 !== null) return tier3;

  // Tier 4 — Fall through to P1 backend / static mock
  console.warn('⚠️  All alert sources unreachable — falling back to P1/local intelligence feed');
  return fetchIntelligenceSignals();
}

export async function fetchIntelligenceSignals(): Promise<IntelligenceSignal[]> {
  try {
    const rawList = await apiClient<any[]>('/intelligence/signals', {}, 'INTELLIGENCE_SERVICE');
    return rawList.map(adaptIntelligenceSignal);
  } catch (err) {
    try {
      const rawList = await apiClient<any[]>('/api/intelligence/signals', {}, 'INTELLIGENCE_SERVICE');
      return rawList.map(adaptIntelligenceSignal);
    } catch (_) {
      // Local fallback mock
      return [
        adaptIntelligenceSignal({
          id: 'FALLBACK-SIG-01',
          title: 'Strait of Hormuz Maritime Security Alert',
          summary: 'Heightened naval patrol activity and insurance premium surcharges reported along Hormuz corridor.',
          category: 'Chokepoints',
          source: 'Urja Setu Local Intelligence Feed',
          timestamp: new Date().toISOString(),
          urgency: 'HIGH',
          location: 'Strait of Hormuz',
          impact_summary: 'Monitored for energy security impacts.'
        })
      ];
    }
  }
}

