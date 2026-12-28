"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Activity, AlertTriangle, Cpu, Gauge, LogOut, Radio, ShieldCheck } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { Alert, AnomalyDetectorStatus, apiRequest, FailureFeatures, FailureModelStatus, FailurePrediction, login, Machine, SimulationStatus, Telemetry } from "@/lib/api";

function Metric({ label, value, icon: Icon, tone }: { label: string; value: string | number; icon: typeof Cpu; tone: string }) {
  return (
    <article className="metric-card">
      <div className={`metric-icon ${tone}`}><Icon size={20} /></div>
      <p>{label}</p>
      <strong>{value}</strong>
    </article>
  );
}

function LoginPanel({ onLogin }: { onLogin: (token: string) => void }) {
  const [email, setEmail] = useState("admin@sentinelai.local");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      onLogin(await login(email, password));
    } catch (loginError) {
      setError(loginError instanceof Error ? loginError.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return <main className="login-shell"><form className="login-card" onSubmit={submit}>
    <div className="brand"><span className="brand-mark">S</span><span>SentinelAI</span></div>
    <h1>Industrial intelligence, live.</h1>
    <p>Sign in to the predictive maintenance command center.</p>
    <label>Email<input value={email} onChange={(event) => setEmail(event.target.value)} type="email" required /></label>
    <label>Password<input value={password} onChange={(event) => setPassword(event.target.value)} type="password" required /></label>
    {error && <p className="error">{error}</p>}
    <button type="submit" disabled={loading}>{loading ? "Connecting…" : "Enter command center"}</button>
  </form></main>;
}

function FailureRiskPanel({ token }: { token: string }) {
  const model = useQuery({ queryKey: ["failure-model", token], queryFn: () => apiRequest<FailureModelStatus>("/ml/models/latest", token), refetchInterval: 30_000 });
  const [inputs, setInputs] = useState({ air_temperature_k: "300.15", process_temperature_k: "310.15", rotational_speed_rpm: "1500", torque_nm: "40", tool_wear_min: "120" });
  const prediction = useMutation({
    mutationFn: (features: FailureFeatures) => apiRequest<FailurePrediction>("/ml/predict", token, { method: "POST", body: JSON.stringify(features) }),
  });
  const fields: { key: keyof typeof inputs; label: string; unit: string; min: number; max: number; step: string }[] = [
    { key: "air_temperature_k", label: "Air temperature", unit: "K", min: 150, max: 500, step: "0.01" },
    { key: "process_temperature_k", label: "Process temperature", unit: "K", min: 150, max: 500, step: "0.01" },
    { key: "rotational_speed_rpm", label: "Rotational speed", unit: "rpm", min: 0, max: 50000, step: "1" },
    { key: "torque_nm", label: "Torque", unit: "Nm", min: 0, max: 10000, step: "0.1" },
    { key: "tool_wear_min", label: "Tool wear", unit: "min", min: 0, max: 100000, step: "1" },
  ];
  function submit(event: FormEvent) {
    event.preventDefault();
    prediction.mutate(Object.fromEntries(Object.entries(inputs).map(([key, value]) => [key, Number(value)])) as FailureFeatures);
  }
  const result = prediction.data;
  const riskPercent = result ? result.failure_probability * 100 : null;

  return <section className="risk-layout">
    <article className="panel risk-form-panel">
      <div className="panel-title"><div><p>AI4I 2020 RANDOM FOREST</p><h2>Estimate failure risk</h2></div><span className={`badge ${model.data?.trained ? "ready-badge" : ""}`}>{model.isLoading ? "Loading model…" : model.data?.trained ? "Model ready" : "Model unavailable"}</span></div>
      <p className="risk-intro">Enter the five process measurements used by the model. Values should reflect one machine observation.</p>
      {model.data?.report && <p className="model-meta">{model.data.report.sample_count.toLocaleString()} training rows · {model.data.report.model_version} · ROC AUC {model.data.report.metrics.roc_auc.toFixed(3)}</p>}
      {model.error && <p className="error">{model.error.message}</p>}
      <form className="risk-form" onSubmit={submit}>
        {fields.map((field) => <label key={field.key}>{field.label}<span className="input-with-unit"><input type="number" min={field.min} max={field.max} step={field.step} required value={inputs[field.key]} onChange={(event) => setInputs((current) => ({ ...current, [field.key]: event.target.value }))} /><small>{field.unit}</small></span></label>)}
        <button type="submit" disabled={prediction.isPending}>{prediction.isPending ? "Estimating…" : model.data?.trained ? "Estimate failure risk" : "Initialize model and estimate"}</button>
      </form>
      {model.data?.detail && <p className="error">The model could not initialize: {model.data.detail}</p>}
      {prediction.error && <p className="error">{prediction.error.message}</p>}
    </article>
    <article className="panel prediction-panel">
      <div className="panel-title"><div><p>MODEL OUTPUT</p><h2>Prediction</h2></div><div className="metric-icon blue"><Gauge size={20} /></div></div>
      {result && riskPercent !== null ? <div className="prediction-result"><strong className={riskPercent >= 50 ? "high-risk" : ""}>{riskPercent.toFixed(1)}%</strong><span>estimated failure probability</span><div className="risk-meter"><i style={{ width: `${Math.min(100, riskPercent)}%` }} /></div><p>Random forest tree spread: {(result.uncertainty_stddev * 100).toFixed(1)} percentage points</p><small>{result.model_version}</small></div> : <p className="empty">Submit machine measurements to see the model estimate here.</p>}
      <p className="model-note">A model estimate for demonstration and decision support. It is not a guaranteed failure prediction or remaining-useful-life estimate.</p>
    </article>
  </section>;
}

export function Dashboard() {
  const [token, setToken] = useState("");
  const [selectedMachineId, setSelectedMachineId] = useState("");
  const [view, setView] = useState<"overview" | "monitoring" | "intelligence" | "alerts" | "risk">("overview");
  useEffect(() => setToken(window.localStorage.getItem("sentinel-token") ?? ""), []);
  const authenticated = Boolean(token);
  const machines = useQuery({ queryKey: ["machines", token], enabled: authenticated, queryFn: () => apiRequest<Machine[]>("/machines", token), refetchInterval: 5_000 });
  const alerts = useQuery({ queryKey: ["alerts", token], enabled: authenticated, queryFn: () => apiRequest<Alert[]>("/alerts?status=open", token), refetchInterval: 5_000 });
  const simulator = useQuery({ queryKey: ["simulator", token], enabled: authenticated, queryFn: () => apiRequest<SimulationStatus>("/simulation/status", token), refetchInterval: 5_000 });
  const detector = useQuery({ queryKey: ["anomaly-detector", token], enabled: authenticated, queryFn: () => apiRequest<AnomalyDetectorStatus>("/anomaly-detector/status", token), refetchInterval: 15_000 });
  const activeMachineId = selectedMachineId || machines.data?.[0]?.id || "";
  const telemetry = useQuery({ queryKey: ["telemetry", token, activeMachineId], enabled: Boolean(activeMachineId), queryFn: () => apiRequest<Telemetry[]>(`/machines/${activeMachineId}/telemetry?limit=40`, token), refetchInterval: 5_000 });
  const chartData = useMemo(() => [...(telemetry.data ?? [])].reverse().map((point) => ({ ...point, time: new Date(point.recorded_at).toLocaleTimeString([], { minute: "2-digit", second: "2-digit" }) })), [telemetry.data]);

  function handleLogin(nextToken: string) {
    window.localStorage.setItem("sentinel-token", nextToken);
    setToken(nextToken);
  }
  if (!authenticated) return <LoginPanel onLogin={handleLogin} />;
  const operational = machines.data?.filter((machine) => machine.status === "operational").length ?? 0;
  const pageCopy = {
    overview: ["Fleet Overview", "Live backend telemetry · all values marked simulated"],
    monitoring: ["Machine Monitoring", "Inspect connected assets and their latest sensor signals"],
    intelligence: ["Live Intelligence", "Recent telemetry readings from the selected machine"],
    alerts: ["Alerts", "Open conditions detected across the simulated fleet"],
    risk: ["Failure Risk", "Estimate failure probability from machine process measurements"],
  } as const;
  const navItems = [
    { id: "overview", label: "Overview", icon: Activity },
    { id: "monitoring", label: "Machine Monitoring", icon: Cpu },
    { id: "intelligence", label: "Live Intelligence", icon: Radio },
    { id: "alerts", label: "Alerts", icon: AlertTriangle },
    { id: "risk", label: "Failure Risk", icon: Gauge },
  ] as const;
  const alertItems = alerts.data?.length ? alerts.data.map((alert) => <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} key={alert.id} className={`alert-item ${alert.category}`}><AlertTriangle size={17} /><div><strong>{alert.category.toUpperCase()} · {alert.alert_type.replaceAll("_", " ")}</strong><p>{alert.recommended_action}</p></div></motion.div>) : <p className="empty">No open anomaly alerts. The queue updates from real detector events.</p>;

  return <main className="app-shell">
    <aside className="sidebar"><div className="brand"><span className="brand-mark">S</span><span>SentinelAI</span></div><nav aria-label="Main navigation">
      {navItems.map(({ id, label, icon: Icon }) => <button type="button" key={id} className={view === id ? "active" : ""} aria-current={view === id ? "page" : undefined} onClick={() => setView(id)}><Icon size={18} />{label}</button>)}
    </nav><button className="signout" onClick={() => { window.localStorage.removeItem("sentinel-token"); setToken(""); }}><LogOut size={17} />Sign out</button></aside>
    <section className="content"><header><div><p className="eyebrow">OPERATIONS COMMAND CENTER</p><h1>{pageCopy[view][0]}</h1><span>{pageCopy[view][1]}</span></div><div className={`simulator-state ${simulator.data?.running ? "online" : "offline"}`}><span />{simulator.data?.running ? "Simulator online" : "Simulator unavailable"}</div></header>
      {machines.error && <p className="error">{machines.error.message}</p>}
      {view === "overview" && <div className="metrics"><Metric label="Fleet machines" value={machines.data?.length ?? "—"} icon={Cpu} tone="blue" /><Metric label="Operational" value={operational || "—"} icon={ShieldCheck} tone="green" /><Metric label="Open alerts" value={alerts.data?.length ?? "—"} icon={AlertTriangle} tone="amber" /><Metric label="Simulation cycles" value={simulator.data?.ticks_completed ?? "—"} icon={Radio} tone="cyan" /></div>}
      {(view === "overview" || view === "monitoring") && <section className={`grid ${view === "monitoring" ? "monitoring-grid" : ""}`}><article className="panel chart-panel"><div className="panel-title"><div><p>REAL-TIME SIGNALS</p><h2>{machines.data?.find((machine) => machine.id === activeMachineId)?.name ?? "Loading machine…"}</h2></div><select aria-label="Select machine" value={activeMachineId} onChange={(event) => setSelectedMachineId(event.target.value)}>{machines.data?.map((machine) => <option key={machine.id} value={machine.id}>{machine.machine_code} · {machine.name}</option>)}</select></div><div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="temperature" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#49b7ff" stopOpacity={0.45} /><stop offset="100%" stopColor="#49b7ff" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#23354a" strokeDasharray="4 4" /><XAxis dataKey="time" stroke="#71849b" tickLine={false} axisLine={false} /><YAxis stroke="#71849b" tickLine={false} axisLine={false} /><Tooltip contentStyle={{ background: "#0e1b2b", border: "1px solid #28415c", borderRadius: 12 }} /><Area type="monotone" dataKey="temperature_c" name="Temperature °C" stroke="#49b7ff" fill="url(#temperature)" strokeWidth={2.5} /></AreaChart></ResponsiveContainer></div></article>
        {view === "overview" && <article className="panel alerts-panel"><div className="panel-title"><div><p>ACTIVE CONDITIONS</p><h2>Alert queue</h2></div><span className="badge">{alerts.data?.length ?? 0} open</span></div><div className="alert-list">{alertItems}</div></article>}</section>}
      {view === "intelligence" && <section className="panel intelligence-panel"><div className="panel-title"><div><p>TELEMETRY STREAM</p><h2>{machines.data?.find((machine) => machine.id === activeMachineId)?.name ?? "Select a machine"}</h2></div><select aria-label="Select machine for telemetry" value={activeMachineId} onChange={(event) => setSelectedMachineId(event.target.value)}>{machines.data?.map((machine) => <option key={machine.id} value={machine.id}>{machine.machine_code} · {machine.name}</option>)}</select></div><div className="table-wrap"><table><thead><tr><th>Recorded</th><th>Temperature</th><th>Vibration</th><th>Pressure</th><th>RPM</th><th>State</th><th>Source</th></tr></thead><tbody>{telemetry.data?.map((reading) => <tr key={reading.id}><td>{new Date(reading.recorded_at).toLocaleTimeString()}</td><td>{reading.temperature_c.toFixed(1)} °C</td><td>{reading.vibration_mm_s.toFixed(2)} mm/s</td><td>{reading.pressure_bar.toFixed(1)} bar</td><td>{reading.rpm}</td><td>{reading.operating_state}</td><td>{reading.source}</td></tr>)}</tbody></table>{telemetry.isLoading && <p className="empty">Loading telemetry…</p>}{!telemetry.isLoading && !telemetry.data?.length && <p className="empty">No telemetry readings are available for this machine yet.</p>}</div></section>}
      {view === "alerts" && <><article className="panel detector-panel"><div className="panel-title"><div><p>PHASE 5 ANOMALY DETECTOR</p><h2>Detection status</h2></div><span className={`badge ${detector.data?.trained ? "ready-badge" : ""}`}>{detector.data?.trained ? "Active" : "Collecting baseline"}</span></div><p>{detector.data?.report ? `Isolation Forest ${detector.data.report.detector_version} is evaluating incoming telemetry. It was trained from ${detector.data.report.baseline_reading_count} ${detector.data.report.baseline_machine_code} baseline readings.` : "The Isolation Forest trains automatically after the simulator records 20 baseline readings for M-001. New anomalies create alerts in the queue below."}</p></article><article className="panel full-alerts-panel"><div className="panel-title"><div><p>ACTIVE CONDITIONS</p><h2>Alert queue</h2></div><span className="badge">{alerts.data?.length ?? 0} open</span></div><div className="alert-list">{alertItems}</div></article></>}
      {view === "risk" && <FailureRiskPanel token={token} />}
      {(view === "overview" || view === "monitoring") && <section className="panel fleet-panel"><div className="panel-title"><div><p>CONNECTED ASSETS</p><h2>Machine fleet</h2></div><span className="badge">{simulator.data?.interval_seconds ?? 0}s sampling</span></div><div className="machine-list">{machines.data?.map((machine) => <button onClick={() => setSelectedMachineId(machine.id)} key={machine.id} className={machine.id === activeMachineId ? "machine selected" : "machine"}><span className="machine-code">{machine.machine_code}</span><span>{machine.name}</span><small>{machine.location}</small><i className={machine.status} />{machine.status}</button>)}</div></section>}
    </section>
  </main>;
}

