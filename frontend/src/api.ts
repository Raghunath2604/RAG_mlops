export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8010';

export type SystemStatus = {
  api: {
    status: string;
    version: string;
    provider: string;
  };
  model: {
    path: string;
    exists: boolean;
    loaded: boolean;
    features: string[];
  };
  database: {
    status: string;
    database_path: string;
    prediction_events: number;
  };
  mlops: DriftStatus;
  links: ServiceLinks;
};

export type ServiceLinks = {
  api_docs: string;
  api_health: string;
  grafana: string;
  grafana_dashboard: string;
  prometheus: string;
  mlflow: string;
};

export type DriftStatus = {
  reference_data_exists: boolean;
  current_data_exists: boolean;
  drift_report_exists: boolean;
  reference_rows: number;
  current_rows: number;
  drift_report_path: string;
};

export type Prediction = {
  database_id: number;
  prediction: number;
  prediction_label: string;
  precipitation_probability: number | null;
  source?: Record<string, unknown>;
};

export type PredictionEvent = {
  id: number;
  created_at: string;
  source: string;
  latitude: number | null;
  longitude: number | null;
  prediction: number;
  prediction_label: string;
  precipitation_probability: number | null;
  features: Record<string, number>;
  metadata: Record<string, unknown> | null;
};

export type DemoTrafficResult = {
  generated: number;
  predictions: Array<Prediction & { location: string }>;
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json'
    },
    ...options
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getSystemStatus(): Promise<SystemStatus> {
  return request<SystemStatus>('/system/status');
}

export function getRecentPredictions(limit = 10): Promise<{ predictions: PredictionEvent[] }> {
  return request<{ predictions: PredictionEvent[] }>(`/predictions/recent?limit=${limit}`);
}

export function predictRealtime(latitude: number, longitude: number): Promise<Prediction> {
  return request<Prediction>(
    `/predict/realtime?latitude=${encodeURIComponent(latitude)}&longitude=${encodeURIComponent(longitude)}`
  );
}

export function generateDemoTraffic(): Promise<DemoTrafficResult> {
  return request<DemoTrafficResult>('/demo/traffic', {
    method: 'POST'
  });
}

