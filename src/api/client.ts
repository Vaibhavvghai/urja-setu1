import { ApiError } from './errors';

const FASTAPI_BASE_URL = (import.meta as any).env?.VITE_FASTAPI_BASE_URL || 'http://localhost:8000';

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {},
  moduleName = 'FASTAPI_CLIENT'
): Promise<T> {
  const url = endpoint.startsWith('http') ? endpoint : `${FASTAPI_BASE_URL}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    'X-Client-Platform': 'UrjaSetu-Frontend-P4',
    ...options.headers,
  };

  try {
    const response = await fetch(url, { ...options, headers });
    
    if (!response.ok) {
      let errorMessage = `HTTP ${response.status} ${response.statusText}`;
      let correlationId: string | undefined;
      let details: any;

      try {
        const errJson = await response.json();
        if (errJson.detail) {
          errorMessage = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        } else if (errJson.error) {
          errorMessage = errJson.error;
        } else if (errJson.message) {
          errorMessage = errJson.message;
        }
        correlationId = errJson.correlationId || response.headers.get('x-correlation-id') || undefined;
        details = errJson.details;
      } catch (_) {
        // Fallback to text message
      }

      throw new ApiError(errorMessage, response.status, moduleName, correlationId, details);
    }

    return (await response.json()) as T;
  } catch (err: any) {
    if (err instanceof ApiError) throw err;
    throw new ApiError(err.message || 'Network request failed', 0, moduleName);
  }
}
