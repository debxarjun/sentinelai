"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Activity, AlertTriangle, Cpu, LogOut, Radio, ShieldCheck } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { Alert, apiRequest, login, Machine, SimulationStatus, Telemetry } from "@/lib/api";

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

export function Dashboard() {
  const [token, setToken] = useState("");
  const [selectedMachineId, setSelectedMachineId] = useState("");
  useEffect(() => setToken(window.localStorage.getItem("sentinel-token") ?? ""), []);
  const authenticated = Boolean(token);
  const machines = useQuery({ queryKey: ["machines", token], enabled: authenticated, queryFn: () => apiRequest<Machine[]>("/machines", token), refetchInterval: 5_000 });
  const alerts = useQuery({ queryKey: ["alerts", token], enabled: authenticated, queryFn: () => apiRequest<Alert[]>("/alerts?status=open", token), refetchInterval: 5_000 });
  const simulator = useQuery({ queryKey: ["simulator", token], enabled: authenticated, queryFn: () => apiRequest<SimulationStatus>("/simulation/status", token), refetchInterval: 5_000 });
  const activeMachineId = selectedMachineId || machines.data?.[0]?.id || "";
  const telemetry = useQuery({ queryKey: ["telemetry", token, activeMachineId], enabled: Boolean(activeMachineId), queryFn: () => apiRequest<Telemetry[]>(`/machines/${activeMachineId}/telemetry?limit=40`, token), refetchInterval: 5_000 });
  const chartData = useMemo(() => [...(telemetry.data ?? [])].reverse().map((point) => ({ ...point, time: new Date(point.recorded_at).toLocaleTimeString([], { minute: "2-digit", second: "2-digit" }) })), [telemetry.data]);

  function handleLogin(nextToken: string) {
    window.localStorage.setItem("sentinel-token", nextToken);
    setToken(nextToken);
  }
  if (!authenticated) return <LoginPanel onLogin={handleLogin} />;
  const operational = machines.data?.filter((machine) => machine.status === "operational").length ?? 0;

  return <main className="app-shell">
    <aside className="sidebar"><div className="brand"><span className="brand-mark">S</span><span>SentinelAI</span></div><nav>
      <a className="active"><Activity size={18} />Overview</a><a><Cpu size={18} />Machine Monitoring</a><a><Radio size={18} />Live Intelligence</a><a><AlertTriangle size={18} />Alerts</a>
    </nav><button className="signout" onClick={() => { window.localStorage.removeItem("sentinel-token"); setToken(""); }}><LogOut size={17} />Sign out</button></aside>
    <section className="content"><header><div><p className="eyebrow">OPERATIONS COMMAND CENTER</p><h1>Fleet Overview</h1><span>Live backend telemetry · all values marked simulated</span></div><div className={`simulator-state ${simulator.data?.running ? "online" : "offline"}`}><span />{simulator.data?.running ? "Simulator online" : "Simulator unavailable"}</div></header>
      {machines.error && <p className="error">{machines.error.message}</p>}
      <div className="metrics"><Metric label="Fleet machines" value={machines.data?.length ?? "—"} icon={Cpu} tone="blue" /><Metric label="Operational" value={operational || "—"} icon={ShieldCheck} tone="green" /><Metric label="Open alerts" value={alerts.data?.length ?? "—"} icon={AlertTriangle} tone="amber" /><Metric label="Simulation cycles" value={simulator.data?.ticks_completed ?? "—"} icon={Radio} tone="cyan" /></div>
      <section className="grid"><article className="panel chart-panel"><div className="panel-title"><div><p>REAL-TIME SIGNALS</p><h2>{machines.data?.find((machine) => machine.id === activeMachineId)?.name ?? "Loading machine…"}</h2></div><select value={activeMachineId} onChange={(event) => setSelectedMachineId(event.target.value)}>{machines.data?.map((machine) => <option key={machine.id} value={machine.id}>{machine.machine_code} · {machine.name}</option>)}</select></div><div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="temperature" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#49b7ff" stopOpacity={0.45} /><stop offset="100%" stopColor="#49b7ff" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#23354a" strokeDasharray="4 4" /><XAxis dataKey="time" stroke="#71849b" tickLine={false} axisLine={false} /><YAxis stroke="#71849b" tickLine={false} axisLine={false} /><Tooltip contentStyle={{ background: "#0e1b2b", border: "1px solid #28415c", borderRadius: 12 }} /><Area type="monotone" dataKey="temperature_c" name="Temperature °C" stroke="#49b7ff" fill="url(#temperature)" strokeWidth={2.5} /></AreaChart></ResponsiveContainer></div></article>
        <article className="panel alerts-panel"><div className="panel-title"><div><p>ACTIVE CONDITIONS</p><h2>Alert queue</h2></div><span className="badge">{alerts.data?.length ?? 0} open</span></div><div className="alert-list">{alerts.data?.length ? alerts.data.map((alert) => <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} key={alert.id} className={`alert-item ${alert.category}`}><AlertTriangle size={17} /><div><strong>{alert.category.toUpperCase()} · {alert.alert_type.replace("_", " ")}</strong><p>{alert.recommended_action}</p></div></motion.div>) : <p className="empty">No open anomaly alerts. The queue updates from real detector events.</p>}</div></article></section>
      <section className="panel fleet-panel"><div className="panel-title"><div><p>CONNECTED ASSETS</p><h2>Machine fleet</h2></div><span className="badge">{simulator.data?.interval_seconds ?? 0}s sampling</span></div><div className="machine-list">{machines.data?.map((machine) => <button onClick={() => setSelectedMachineId(machine.id)} key={machine.id} className={machine.id === activeMachineId ? "machine selected" : "machine"}><span className="machine-code">{machine.machine_code}</span><span>{machine.name}</span><small>{machine.location}</small><i className={machine.status} />{machine.status}</button>)}</div></section>
    </section>
  </main>;
}
