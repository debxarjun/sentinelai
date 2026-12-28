export type Machine = {
  id: string;
  machine_code: string;
  name: string;
  machine_type: string;
  location: string;
  status: string;
  is_simulated: boolean;
};

export type Telemetry = {
  id: string;
  machine_id: string;
  temperature_c: number;
  vibration_mm_s: number;
  pressure_bar: number;
  rpm: number;
  operating_state: string;
  recorded_at: string;
  source: string;
};

export type Alert = {
  id: string;
  machine_id: string;
  category: string;
  alert_type: string;
  status: string;
  recommended_action: string;
  created_at: string;
};

export type SimulationStatus = {
  running: boolean;
  interval_seconds: number;
  ticks_completed: number;
  machine_profiles: Record<string, string>;
};

export type FailureFeatures = {
  air_temperature_k: number;
  process_temperature_k: number;
  rotational_speed_rpm: number;
  torque_nm: number;
  tool_wear_min: number;
};

export type FailurePrediction = {
  failure_probability: number;
  uncertainty_stddev: number;
  model_version: string;
  note: string;
};

export type FailureModelStatus = {
  trained: boolean;
  detail?: string | null;
  report: {
    model_version: string;
    trained_at: string;
    dataset_name: string;
    sample_count: number;
    positive_samples: number;
    metrics: { precision: number; recall: number; roc_auc: number };
  } | null;
};

export type AnomalyDetectorStatus = {
  trained: boolean;
  report: {
    detector_version: string;
    trained_at: string;
    baseline_machine_code: string;
    baseline_reading_count: number;
  } | null;
};

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export async function apiRequest<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unable to reach the API" }));
    throw new Error(error.detail ?? "Request failed");
  }
  return response.json() as Promise<T>;
}

export async function login(email: string, password: string): Promise<string> {
  const response = await fetch(`${apiUrl}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username: email, password }),
  });
  if (!response.ok) throw new Error("Login failed. Check your email and password.");
  const body = (await response.json()) as { access_token: string };
  return body.access_token;
}

