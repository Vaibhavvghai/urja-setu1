export class ApiError extends Error {
  public readonly status: number;
  public readonly moduleName: string;
  public readonly correlationId?: string;
  public readonly details?: any;

  constructor(message: string, status = 500, moduleName = 'GLOBAL', correlationId?: string, details?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.moduleName = moduleName;
    this.correlationId = correlationId;
    this.details = details;
  }
}
