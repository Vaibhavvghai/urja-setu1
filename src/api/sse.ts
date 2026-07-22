import { StreamingEvent } from '../types/integration';

export type EventCallback = (event: StreamingEvent) => void;
export type ConnectionStatusCallback = (status: 'CONNECTING' | 'CONNECTED' | 'RECONNECTING' | 'DISCONNECTED') => void;

class SseStreamManager {
  private eventSource: EventSource | null = null;
  private listeners: Map<string, Set<EventCallback>> = new Map();
  private statusListeners: Set<ConnectionStatusCallback> = new Set();
  private processedEventIds: Set<string> = new Set();
  private reconnectAttempt = 0;
  private maxReconnectDelay = 30000; // 30 seconds
  private isExplicitlyClosed = false;
  private reconciliationCallback?: () => void;

  public setReconciliationCallback(fn: () => void) {
    this.reconciliationCallback = fn;
  }

  public subscribe(eventType: string, callback: EventCallback): () => void {
    if (!this.listeners.has(eventType)) {
      this.listeners.set(eventType, new Set());
    }
    this.listeners.get(eventType)!.add(callback);

    if (!this.eventSource && !this.isExplicitlyClosed) {
      this.connect();
    }

    return () => {
      const set = this.listeners.get(eventType);
      if (set) {
        set.delete(callback);
        if (set.size === 0) {
          this.listeners.delete(eventType);
        }
      }
      if (this.listeners.size === 0) {
        this.disconnect();
      }
    };
  }

  public onStatusChange(callback: ConnectionStatusCallback): () => void {
    this.statusListeners.add(callback);
    return () => {
      this.statusListeners.delete(callback);
    };
  }

  private notifyStatus(status: 'CONNECTING' | 'CONNECTED' | 'RECONNECTING' | 'DISCONNECTED') {
    this.statusListeners.forEach(fn => fn(status));
  }

  public connect() {
    this.isExplicitlyClosed = false;
    const streamUrl = (import.meta as any).env?.VITE_STREAM_URL || '/api/events/stream';
    this.notifyStatus(this.reconnectAttempt > 0 ? 'RECONNECTING' : 'CONNECTING');

    try {
      this.eventSource = new EventSource(streamUrl);

      this.eventSource.onopen = () => {
        this.notifyStatus('CONNECTED');
        const wasReconnecting = this.reconnectAttempt > 0;
        this.reconnectAttempt = 0;

        if (wasReconnecting && this.reconciliationCallback) {
          this.reconciliationCallback();
        }
      };

      this.eventSource.onmessage = (e) => {
        try {
          const data: StreamingEvent = JSON.parse(e.data);
          this.handleIncomingEvent(data);
        } catch (err) {
          console.error('Failed to parse SSE payload:', err);
        }
      };

      this.eventSource.onerror = () => {
        if (this.isExplicitlyClosed) return;
        this.notifyStatus('RECONNECTING');
        this.cleanupEventSource();
        this.scheduleReconnect();
      };
    } catch (err) {
      console.error('SSE Connection failed to initialize:', err);
      this.scheduleReconnect();
    }
  }

  private handleIncomingEvent(event: StreamingEvent) {
    if (this.processedEventIds.has(event.eventId)) {
      return; // Deduplicate
    }
    this.processedEventIds.add(event.eventId);
    if (this.processedEventIds.size > 1000) {
      // Keep set bounded
      const items = Array.from(this.processedEventIds);
      this.processedEventIds = new Set(items.slice(500));
    }

    const callbacks = this.listeners.get(event.eventType);
    if (callbacks) {
      callbacks.forEach(fn => fn(event));
    }

    // Also dispatch wildcard listeners
    const wildcard = this.listeners.get('*');
    if (wildcard) {
      wildcard.forEach(fn => fn(event));
    }
  }

  private scheduleReconnect() {
    this.reconnectAttempt++;
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempt), this.maxReconnectDelay);
    setTimeout(() => {
      if (!this.isExplicitlyClosed) {
        this.connect();
      }
    }, delay);
  }

  private cleanupEventSource() {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
  }

  public disconnect() {
    this.isExplicitlyClosed = true;
    this.cleanupEventSource();
    this.notifyStatus('DISCONNECTED');
  }
}

export const sseStreamManager = new SseStreamManager();
