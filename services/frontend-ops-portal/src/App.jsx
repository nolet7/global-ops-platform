import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import "./styles.css";

const host = window.location.hostname;
const DEVICE_API = "/api/devices";
const SUPPORT_API = "/api/support";
const PRINT_API = "/api/print";
const EXPERIENCE_API = "/api/experience";
const SECURITY_API = "/api/security";

const initialDeviceForm = {
  device_id: "",
  serial_number: "",
  user_name: "",
  region: "us-east",
  model: "EliteBook 840",
  status: "active",
  firmware_version: "1.0.0",
};

const initialCaseForm = {
  case_id: "",
  device_id: "",
  region: "us-east",
  severity: "medium",
  status: "open",
  summary: "",
};

const initialPrintForm = {
  printer_id: "",
  site_name: "",
  region: "us-east",
  queue_status: "healthy",
  printer_status: "online",
  toner_level: 100,
  failed_jobs: 0,
  model: "HP LaserJet Enterprise MFP",
};

const initialExperienceForm = {
  endpoint_id: "",
  app_name: "",
  region: "us-east",
  status: "healthy",
  latency_ms: 100,
  availability_pct: 99.9,
  error_rate_pct: 0.1,
  active_users: 100,
};

const initialSecurityForm = {
  event_id: "",
  title: "",
  source: "identity",
  severity: "medium",
  region: "us-east",
  status: "open",
  asset_id: "",
  correlation_key: "",
  description: "",
};

function NavButton({ active, onClick, children }) {
  return (
    <button
      type="button"
      className={active ? "nav-button nav-button-active" : "nav-button"}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

function StatusBadge({ value }) {
  const text = String(value || "unknown").toLowerCase();
  let cls = "badge";
  if (["healthy", "active", "online", "closed", "contained"].includes(text)) cls += " badge-good";
  else if (["warning", "degraded", "investigating", "in_progress", "medium"].includes(text)) cls += " badge-warn";
  else if (["critical", "high", "offline", "open", "down", "error"].includes(text)) cls += " badge-bad";
  else cls += " badge-neutral";
  return <span className={cls}>{value}</span>;
}

function MetricCard({ title, value, subtitle }) {
  return (
    <div className="metric-card">
      <div className="metric-title">{title}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-subtitle">{subtitle}</div>
    </div>
  );
}

function MessageBanner({ text }) {
  if (!text) return null;
  const isError = text.toLowerCase().startsWith("error");
  return <div className={isError ? "message message-error" : "message message-success"}>{text}</div>;
}

function EmptyTableRow({ colSpan, title = "No data available", detail = "There are no records to display right now." }) {
  return (
    <tr>
      <td colSpan={colSpan}>
        <div className="empty-state">
          <div className="empty-title">{title}</div>
          <div className="empty-detail">{detail}</div>
        </div>
      </td>
    </tr>
  );
}

function Panel({ title, children }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>{title}</h2>
      </div>
      {children}
    </section>
  );
}

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [loading, setLoading] = useState(false);
  const [authMessage, setAuthMessage] = useState("");

  const [devices, setDevices] = useState([]);
  const [cases, setCases] = useState([]);
  const [printers, setPrinters] = useState([]);
  const [experiences, setExperiences] = useState([]);
  const [securityEvents, setSecurityEvents] = useState([]);
  const [opsAudit, setOpsAudit] = useState([]);

  const [deviceMeta, setDeviceMeta] = useState({ regions: [], statuses: [] });
  const [caseMeta, setCaseMeta] = useState({ regions: [], statuses: [], severities: [] });
  const [printMeta, setPrintMeta] = useState({ regions: [], queue_statuses: [], printer_statuses: [] });
  const [experienceMeta, setExperienceMeta] = useState({ regions: [], statuses: [] });
  const [securityMeta, setSecurityMeta] = useState({ regions: [], severities: [], sources: [], statuses: [] });

  const [deviceMessage, setDeviceMessage] = useState("");
  const [caseMessage, setCaseMessage] = useState("");
  const [printMessage, setPrintMessage] = useState("");
  const [experienceMessage, setExperienceMessage] = useState("");
  const [securityMessage, setSecurityMessage] = useState("");

  const [deviceForm, setDeviceForm] = useState(initialDeviceForm);
  const [caseForm, setCaseForm] = useState(initialCaseForm);
  const [printForm, setPrintForm] = useState(initialPrintForm);
  const [experienceForm, setExperienceForm] = useState(initialExperienceForm);
  const [securityForm, setSecurityForm] = useState(initialSecurityForm);

  const [loginForm, setLoginForm] = useState({ username: "admin", password: "admin123" });
  const [session, setSession] = useState(() => {
    const saved = localStorage.getItem("gop-session");
    return saved ? JSON.parse(saved) : null;
  });

  const [opsSearch, setOpsSearch] = useState("");
  const [opsServiceFilter, setOpsServiceFilter] = useState("all");
  const [opsActionFilter, setOpsActionFilter] = useState("all");
  const [opsActorFilter, setOpsActorFilter] = useState("all");

  const authHeaders = useMemo(() => {
    if (!session?.token) return {};
    return { Authorization: `Bearer ${session.token}` };
  }, [session]);

  const canEdit = session?.role === "operator" || session?.role === "admin";
  const isAdmin = session?.role === "admin";

  useEffect(() => {
    if (session) localStorage.setItem("gop-session", JSON.stringify(session));
    else localStorage.removeItem("gop-session");
  }, [session]);

  async function login() {
    setLoading(true);
    setAuthMessage("");
    try {
      const res = await axios.post(`/auth/login`, loginForm);
      setSession({
        username: res.data.username,
        role: res.data.role,
        token: res.data.access_token,
      });
      setAuthMessage(`Logged in as ${res.data.username} (${res.data.role})`);
      setPage("dashboard");
    } catch (err) {
      setAuthMessage(`Error: ${normalizeError(err)}`);
    } finally {
      setLoading(false);
    }
  }

  function clearData() {
    setDevices([]);
    setCases([]);
    setPrinters([]);
    setExperiences([]);
    setSecurityEvents([]);
    setOpsAudit([]);
  }

  function logout(message = "Logged out") {
    setSession(null);
    clearData();
    setAuthMessage(message);
  }

  function normalizeError(err) {
    return err?.response?.data?.detail || err?.message || "Request failed";
  }

  function handleApiError(err, setter) {
    const status = err?.response?.status;
    const detail = normalizeError(err);
    const message = `Error: ${detail}`;

    if (setter) setter(message);

    if (status === 401) {
      logout("Session expired or token invalid. Please sign in again.");
    }

    return message;
  }

  async function loadData() {
    if (!session?.token) return;

    const [d, c, p, e, s, da, sa, pa, ea, sea, dm, cm, pm, em, sm] = await Promise.all([
      axios.get(`${DEVICE_API}/devices?limit=100&offset=0&sort_by=device_id&sort_order=asc`, { headers: authHeaders }),
      axios.get(`${SUPPORT_API}/cases?limit=100&offset=0&sort_by=case_id&sort_order=asc`, { headers: authHeaders }),
      axios.get(`${PRINT_API}/printers?limit=100&offset=0&sort_by=printer_id&sort_order=asc`, { headers: authHeaders }),
      axios.get(`${EXPERIENCE_API}/experiences?limit=100&offset=0&sort_by=endpoint_id&sort_order=asc`, { headers: authHeaders }),
      axios.get(`${SECURITY_API}/events?limit=100&offset=0&sort_by=event_id&sort_order=asc`, { headers: authHeaders }),
      axios.get(`${DEVICE_API}/audit-logs?limit=50&offset=0&sort_by=id&sort_order=desc`, { headers: authHeaders }),
      axios.get(`${SUPPORT_API}/audit-logs?limit=50&offset=0&sort_by=id&sort_order=desc`, { headers: authHeaders }),
      axios.get(`${PRINT_API}/audit-logs?limit=50&offset=0&sort_by=id&sort_order=desc`, { headers: authHeaders }),
      axios.get(`${EXPERIENCE_API}/audit-logs?limit=50&offset=0&sort_by=id&sort_order=desc`, { headers: authHeaders }),
      axios.get(`${SECURITY_API}/audit-logs?limit=50&offset=0&sort_by=id&sort_order=desc`, { headers: authHeaders }),
      axios.get(`${DEVICE_API}/metadata`, { headers: authHeaders }),
      axios.get(`${SUPPORT_API}/metadata`, { headers: authHeaders }),
      axios.get(`${PRINT_API}/metadata`, { headers: authHeaders }),
      axios.get(`${EXPERIENCE_API}/metadata`, { headers: authHeaders }),
      axios.get(`${SECURITY_API}/metadata`, { headers: authHeaders }),
    ]);

    setDevices(d.data.items || []);
    setCases(c.data.items || []);
    setPrinters(p.data.items || []);
    setExperiences(e.data.items || []);
    setSecurityEvents(s.data.items || []);
    setOpsAudit(
      [...(da.data.items || []), ...(sa.data.items || []), ...(pa.data.items || []), ...(ea.data.items || []), ...(sea.data.items || [])]
        .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
    );
    setDeviceMeta(dm.data || {});
    setCaseMeta(cm.data || {});
    setPrintMeta(pm.data || {});
    setExperienceMeta(em.data || {});
    setSecurityMeta(sm.data || {});
  }

  useEffect(() => {
    if (session?.token) {
      loadData().catch((err) => handleApiError(err));
    }
  }, [session?.token]);

  async function submitDevice(e) {
    e.preventDefault();
    setLoading(true);
    setDeviceMessage("");
    try {
      const res = await axios.post(`${DEVICE_API}/devices`, deviceForm, { headers: authHeaders });
      setDeviceMessage(`Success: ${res.data.message}`);
      setDeviceForm(initialDeviceForm);
      await loadData();
    } catch (err) {
      handleApiError(err, setDeviceMessage);
    } finally {
      setLoading(false);
    }
  }

  async function submitCase(e) {
    e.preventDefault();
    setLoading(true);
    setCaseMessage("");
    try {
      const res = await axios.post(`${SUPPORT_API}/cases`, caseForm, { headers: authHeaders });
      setCaseMessage(`Success: ${res.data.message}`);
      setCaseForm(initialCaseForm);
      await loadData();
    } catch (err) {
      handleApiError(err, setCaseMessage);
    } finally {
      setLoading(false);
    }
  }

  async function submitPrinter(e) {
    e.preventDefault();
    setLoading(true);
    setPrintMessage("");
    try {
      const res = await axios.post(`${PRINT_API}/printers`, {
        ...printForm,
        toner_level: Number(printForm.toner_level),
        failed_jobs: Number(printForm.failed_jobs),
      }, { headers: authHeaders });
      setPrintMessage(`Success: ${res.data.message}`);
      setPrintForm(initialPrintForm);
      await loadData();
    } catch (err) {
      handleApiError(err, setPrintMessage);
    } finally {
      setLoading(false);
    }
  }

  async function submitExperience(e) {
    e.preventDefault();
    setLoading(true);
    setExperienceMessage("");
    try {
      const res = await axios.post(`${EXPERIENCE_API}/experiences`, {
        ...experienceForm,
        latency_ms: Number(experienceForm.latency_ms),
        availability_pct: Number(experienceForm.availability_pct),
        error_rate_pct: Number(experienceForm.error_rate_pct),
        active_users: Number(experienceForm.active_users),
      }, { headers: authHeaders });
      setExperienceMessage(`Success: ${res.data.message}`);
      setExperienceForm(initialExperienceForm);
      await loadData();
    } catch (err) {
      handleApiError(err, setExperienceMessage);
    } finally {
      setLoading(false);
    }
  }

  async function submitSecurity(e) {
    e.preventDefault();
    setLoading(true);
    setSecurityMessage("");
    try {
      const res = await axios.post(`${SECURITY_API}/events`, securityForm, { headers: authHeaders });
      setSecurityMessage(`Success: ${res.data.message}`);
      setSecurityForm(initialSecurityForm);
      await loadData();
    } catch (err) {
      handleApiError(err, setSecurityMessage);
    } finally {
      setLoading(false);
    }
  }

  async function deleteCase(caseId) {
    if (!isAdmin || !window.confirm(`Delete case ${caseId}?`)) return;
    try {
      const res = await axios.delete(`${SUPPORT_API}/cases/${caseId}`, { headers: authHeaders });
      setCaseMessage(`Success: ${res.data.message}`);
      await loadData();
    } catch (err) {
      handleApiError(err, setCaseMessage);
    }
  }

  async function deletePrinter(printerId) {
    if (!isAdmin || !window.confirm(`Delete printer ${printerId}?`)) return;
    try {
      const res = await axios.delete(`${PRINT_API}/printers/${printerId}`, { headers: authHeaders });
      setPrintMessage(`Success: ${res.data.message}`);
      await loadData();
    } catch (err) {
      handleApiError(err, setPrintMessage);
    }
  }

  async function deleteExperience(endpointId) {
    if (!isAdmin || !window.confirm(`Delete experience ${endpointId}?`)) return;
    try {
      const res = await axios.delete(`${EXPERIENCE_API}/experiences/${endpointId}`, { headers: authHeaders });
      setExperienceMessage(`Success: ${res.data.message}`);
      await loadData();
    } catch (err) {
      handleApiError(err, setExperienceMessage);
    }
  }

  async function deleteSecurity(eventId) {
    if (!isAdmin || !window.confirm(`Delete event ${eventId}?`)) return;
    try {
      const res = await axios.delete(`${SECURITY_API}/events/${eventId}`, { headers: authHeaders });
      setSecurityMessage(`Success: ${res.data.message}`);
      await loadData();
    } catch (err) {
      handleApiError(err, setSecurityMessage);
    }
  }

  const totalDevices = devices.length;
  const activeDevices = devices.filter((item) => String(item.status || "").toLowerCase() === "active").length;
  const openCases = cases.filter((item) => String(item.status || "").toLowerCase() !== "closed").length;
  const highCriticalCases = cases.filter((item) => ["high", "critical"].includes(String(item.severity || "").toLowerCase()) && String(item.status || "").toLowerCase() !== "closed").length;
  const printAlerts = printers.filter((item) => {
    const queue = String(item.queue_status || "").toLowerCase();
    const printer = String(item.printer_status || "").toLowerCase();
    return ["degraded", "offline", "jammed"].includes(queue) || ["warning", "offline"].includes(printer) || Number(item.failed_jobs || 0) > 0;
  }).length;
  const degradedExperiences = experiences.filter((item) => String(item.status || "").toLowerCase() !== "healthy").length;
  const openSecurity = securityEvents.filter((item) => String(item.status || "").toLowerCase() !== "closed").length;
  const recentActivityCount = opsAudit.slice(0, 10).length;

  const filteredAudit = opsAudit.filter((item) => {
    const hay = `${item.timestamp} ${item.service} ${item.actor} ${item.action} ${item.resource_type} ${item.resource_id} ${item.details}`.toLowerCase();
    const searchOk = !opsSearch || hay.includes(opsSearch.toLowerCase());
    const serviceOk = opsServiceFilter === "all" || item.service === opsServiceFilter;
    const actionOk = opsActionFilter === "all" || item.action === opsActionFilter;
    const actorOk = opsActorFilter === "all" || item.actor === opsActorFilter;
    return searchOk && serviceOk && actionOk && actorOk;
  });

  const serviceOptions = [...new Set(opsAudit.map((item) => item.service))];
  const actorOptions = [...new Set(opsAudit.map((item) => item.actor))];
  const actionOptions = [...new Set(opsAudit.map((item) => item.action))];

  if (!session?.token) {
    return (
      <div className="login-page">
        <div className="login-card">
          <h1>Global Ops Platform</h1>
          <p className="subhead">
            Workforce device operations, support automation, print assurance, experience monitoring, and security correlation.
          </p>
          <div className="login-grid">
            <input
              value={loginForm.username}
              onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
              placeholder="Username"
            />
            <input
              type="password"
              value={loginForm.password}
              onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
              placeholder="Password"
            />
            <button onClick={login} disabled={loading}>
              {loading ? "Signing in..." : "Sign in"}
            </button>
          </div>
          <MessageBanner text={authMessage} />
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <h1>Global Ops Platform</h1>
          <p className="subhead">
            Workforce device operations, support automation, print assurance, experience monitoring, and security correlation.
          </p>
        </div>
        <div className="session-card">
          <div><strong>User:</strong> {session.username}</div>
          <div><strong>Role:</strong> {session.role}</div>
          <button onClick={logout}>Logout</button>
        </div>
      </header>

      <nav className="nav-row">
        <NavButton active={page === "dashboard"} onClick={() => setPage("dashboard")}>Dashboard</NavButton>
        <NavButton active={page === "devices"} onClick={() => setPage("devices")}>Devices</NavButton>
        <NavButton active={page === "cases"} onClick={() => setPage("cases")}>Cases</NavButton>
        <NavButton active={page === "print"} onClick={() => setPage("print")}>Print</NavButton>
        <NavButton active={page === "experience"} onClick={() => setPage("experience")}>Experience</NavButton>
        <NavButton active={page === "security"} onClick={() => setPage("security")}>Security</NavButton>
        <NavButton active={page === "operations"} onClick={() => setPage("operations")}>Operations</NavButton>
      </nav>

      <MessageBanner text={authMessage} />

      {page === "dashboard" && (
        <div className="page-grid">
          <div className="metrics-grid">
            <MetricCard title="Total Devices" value={totalDevices} subtitle="All registered endpoints" />
            <MetricCard title="Active Devices" value={activeDevices} subtitle="Endpoints currently active" />
            <MetricCard title="Open Cases" value={openCases} subtitle="Cases not yet closed" />
            <MetricCard title="High/Critical Cases" value={highCriticalCases} subtitle="Priority support workload" />
            <MetricCard title="Print Alerts" value={printAlerts} subtitle="Printers needing attention" />
            <MetricCard title="Degraded Experience" value={degradedExperiences} subtitle="Services below healthy state" />
            <MetricCard title="Open Security Events" value={openSecurity} subtitle="Events still under action" />
            <MetricCard title="Recent Activity" value={recentActivityCount} subtitle="Latest audit entries shown" />
          </div>

          <div className="dashboard-grid">
            <Panel title="Recent Activity">
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>Service</th>
                      <th>Actor</th>
                      <th>Action</th>
                      <th>Resource</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {opsAudit.length === 0 ? (
                      <EmptyTableRow colSpan={6} title="No recent activity" detail="Actions from all services will appear here once users start working in the platform." />
                    ) : (
                      opsAudit.slice(0, 10).map((item) => (
                        <tr key={`${item.service}-${item.id}`}>
                          <td>{item.timestamp}</td>
                          <td>{item.service}</td>
                          <td>{item.actor}</td>
                          <td><StatusBadge value={item.action} /></td>
                          <td>{item.resource_id}</td>
                          <td>{item.details}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </Panel>

            <Panel title="Operational Summary">
              <div className="summary-stack">
                <div className="summary-row"><span>Total Devices</span><strong>{totalDevices}</strong></div>
                <div className="summary-row"><span>Active Devices</span><strong>{activeDevices}</strong></div>
                <div className="summary-row"><span>Open Cases</span><strong>{openCases}</strong></div>
                <div className="summary-row"><span>High/Critical Cases</span><strong>{highCriticalCases}</strong></div>
                <div className="summary-row"><span>Print Alerts</span><strong>{printAlerts}</strong></div>
                <div className="summary-row"><span>Degraded Experiences</span><strong>{degradedExperiences}</strong></div>
                <div className="summary-row"><span>Open Security Events</span><strong>{openSecurity}</strong></div>
                <div className="summary-row"><span>Recent Activity Entries</span><strong>{recentActivityCount}</strong></div>
              </div>
            </Panel>
          </div>
        </div>
      )}

      {page === "devices" && (
        <div className="two-column">
          <Panel title="Register Device">
            <form className="form-stack" onSubmit={submitDevice}>
              <input value={deviceForm.device_id} onChange={(e) => setDeviceForm({ ...deviceForm, device_id: e.target.value })} placeholder="Device ID" />
              <input value={deviceForm.serial_number} onChange={(e) => setDeviceForm({ ...deviceForm, serial_number: e.target.value })} placeholder="Serial Number" />
              <input value={deviceForm.user_name} onChange={(e) => setDeviceForm({ ...deviceForm, user_name: e.target.value })} placeholder="User Name" />
              <select value={deviceForm.region} onChange={(e) => setDeviceForm({ ...deviceForm, region: e.target.value })}>
                {(deviceMeta.regions || ["us-east"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <input value={deviceForm.model} onChange={(e) => setDeviceForm({ ...deviceForm, model: e.target.value })} placeholder="Model" />
              <select value={deviceForm.status} onChange={(e) => setDeviceForm({ ...deviceForm, status: e.target.value })}>
                {(deviceMeta.statuses || ["active"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <input value={deviceForm.firmware_version} onChange={(e) => setDeviceForm({ ...deviceForm, firmware_version: e.target.value })} placeholder="Firmware Version" />
              <button type="submit" disabled={!canEdit || loading}>Add Device</button>
            </form>
            <MessageBanner text={deviceMessage} />
          </Panel>

          <Panel title="Devices">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Serial</th>
                    <th>User</th>
                    <th>Region</th>
                    <th>Model</th>
                    <th>Status</th>
                    <th>Firmware</th>
                  </tr>
                </thead>
                <tbody>
                  {devices.length === 0 ? (
                    <EmptyTableRow colSpan={7} title="No devices registered" detail="Add a device to start linking support cases and security events to real assets." />
                  ) : (
                    devices.map((item) => (
                      <tr key={item.device_id}>
                        <td>{item.device_id}</td>
                        <td>{item.serial_number}</td>
                        <td>{item.user_name}</td>
                        <td>{item.region}</td>
                        <td>{item.model}</td>
                        <td><StatusBadge value={item.status} /></td>
                        <td>{item.firmware_version}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {page === "cases" && (
        <div className="two-column">
          <Panel title="Create Support Case">
            <form className="form-stack" onSubmit={submitCase}>
              <input value={caseForm.case_id} onChange={(e) => setCaseForm({ ...caseForm, case_id: e.target.value })} placeholder="Case ID" />
              <input value={caseForm.device_id} onChange={(e) => setCaseForm({ ...caseForm, device_id: e.target.value })} placeholder="Device ID" />
              <select value={caseForm.region} onChange={(e) => setCaseForm({ ...caseForm, region: e.target.value })}>
                {(caseMeta.regions || ["us-east"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={caseForm.severity} onChange={(e) => setCaseForm({ ...caseForm, severity: e.target.value })}>
                {(caseMeta.severities || ["medium"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={caseForm.status} onChange={(e) => setCaseForm({ ...caseForm, status: e.target.value })}>
                {(caseMeta.statuses || ["open"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <textarea rows="5" value={caseForm.summary} onChange={(e) => setCaseForm({ ...caseForm, summary: e.target.value })} placeholder="Summary" />
              <button type="submit" disabled={!canEdit || loading}>Create Case</button>
            </form>
            <MessageBanner text={caseMessage} />
          </Panel>

          <Panel title="Cases">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Device</th>
                    <th>Region</th>
                    <th>Severity</th>
                    <th>Status</th>
                    {isAdmin && <th>Action</th>}
                  </tr>
                </thead>
                <tbody>
                  {cases.length === 0 ? (
                    <EmptyTableRow colSpan={isAdmin ? 6 : 5} title="No support cases" detail="Create a support case to begin tracking incidents against registered devices." />
                  ) : (
                    cases.map((item) => (
                      <tr key={item.case_id}>
                        <td>{item.case_id}</td>
                        <td>{item.device_id}</td>
                        <td>{item.region}</td>
                        <td><StatusBadge value={item.severity} /></td>
                        <td><StatusBadge value={item.status} /></td>
                        {isAdmin && (
                          <td>
                            <button className="danger-button" onClick={() => deleteCase(item.case_id)}>Delete</button>
                          </td>
                        )}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {page === "print" && (
        <div className="two-column">
          <Panel title="Register Printer">
            <form className="form-stack" onSubmit={submitPrinter}>
              <input value={printForm.printer_id} onChange={(e) => setPrintForm({ ...printForm, printer_id: e.target.value })} placeholder="Printer ID" />
              <input value={printForm.site_name} onChange={(e) => setPrintForm({ ...printForm, site_name: e.target.value })} placeholder="Site Name" />
              <select value={printForm.region} onChange={(e) => setPrintForm({ ...printForm, region: e.target.value })}>
                {(printMeta.regions || ["us-east"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={printForm.queue_status} onChange={(e) => setPrintForm({ ...printForm, queue_status: e.target.value })}>
                {(printMeta.queue_statuses || ["healthy"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={printForm.printer_status} onChange={(e) => setPrintForm({ ...printForm, printer_status: e.target.value })}>
                {(printMeta.printer_statuses || ["online"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <input type="number" value={printForm.toner_level} onChange={(e) => setPrintForm({ ...printForm, toner_level: e.target.value })} placeholder="Toner Level" />
              <input type="number" value={printForm.failed_jobs} onChange={(e) => setPrintForm({ ...printForm, failed_jobs: e.target.value })} placeholder="Failed Jobs" />
              <input value={printForm.model} onChange={(e) => setPrintForm({ ...printForm, model: e.target.value })} placeholder="Model" />
              <button type="submit" disabled={!canEdit || loading}>Add Printer</button>
            </form>
            <MessageBanner text={printMessage} />
          </Panel>

          <Panel title="Printers">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Site</th>
                    <th>Region</th>
                    <th>Queue</th>
                    <th>Printer</th>
                    <th>Toner</th>
                    <th>Failed Jobs</th>
                    {isAdmin && <th>Action</th>}
                  </tr>
                </thead>
                <tbody>
                  {printers.length === 0 ? (
                    <EmptyTableRow colSpan={isAdmin ? 8 : 7} title="No printers tracked" detail="Register a printer to begin monitoring queue state, health, and failed jobs." />
                  ) : (
                    printers.map((item) => (
                      <tr key={item.printer_id}>
                        <td>{item.printer_id}</td>
                        <td>{item.site_name}</td>
                        <td>{item.region}</td>
                        <td><StatusBadge value={item.queue_status} /></td>
                        <td><StatusBadge value={item.printer_status} /></td>
                        <td>{item.toner_level}</td>
                        <td>{item.failed_jobs}</td>
                        {isAdmin && (
                          <td>
                            <button className="danger-button" onClick={() => deletePrinter(item.printer_id)}>Delete</button>
                          </td>
                        )}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {page === "experience" && (
        <div className="two-column">
          <Panel title="Register Experience">
            <form className="form-stack" onSubmit={submitExperience}>
              <input value={experienceForm.endpoint_id} onChange={(e) => setExperienceForm({ ...experienceForm, endpoint_id: e.target.value })} placeholder="Endpoint ID" />
              <input value={experienceForm.app_name} onChange={(e) => setExperienceForm({ ...experienceForm, app_name: e.target.value })} placeholder="App Name" />
              <select value={experienceForm.region} onChange={(e) => setExperienceForm({ ...experienceForm, region: e.target.value })}>
                {(experienceMeta.regions || ["us-east"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={experienceForm.status} onChange={(e) => setExperienceForm({ ...experienceForm, status: e.target.value })}>
                {(experienceMeta.statuses || ["healthy"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <input type="number" value={experienceForm.latency_ms} onChange={(e) => setExperienceForm({ ...experienceForm, latency_ms: e.target.value })} placeholder="Latency (ms)" />
              <input type="number" step="0.01" value={experienceForm.availability_pct} onChange={(e) => setExperienceForm({ ...experienceForm, availability_pct: e.target.value })} placeholder="Availability %" />
              <input type="number" step="0.01" value={experienceForm.error_rate_pct} onChange={(e) => setExperienceForm({ ...experienceForm, error_rate_pct: e.target.value })} placeholder="Error Rate %" />
              <input type="number" value={experienceForm.active_users} onChange={(e) => setExperienceForm({ ...experienceForm, active_users: e.target.value })} placeholder="Active Users" />
              <button type="submit" disabled={!canEdit || loading}>Add Experience</button>
            </form>
            <MessageBanner text={experienceMessage} />
          </Panel>

          <Panel title="Experiences">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Endpoint</th>
                    <th>App</th>
                    <th>Region</th>
                    <th>Status</th>
                    <th>Latency</th>
                    <th>Availability</th>
                    <th>Error Rate</th>
                    <th>Users</th>
                    {isAdmin && <th>Action</th>}
                  </tr>
                </thead>
                <tbody>
                  {experiences.length === 0 ? (
                    <EmptyTableRow colSpan={isAdmin ? 9 : 8} title="No experience records" detail="Add an experience record to monitor performance, availability, and user impact." />
                  ) : (
                    experiences.map((item) => (
                      <tr key={item.endpoint_id}>
                        <td>{item.endpoint_id}</td>
                        <td>{item.app_name}</td>
                        <td>{item.region}</td>
                        <td><StatusBadge value={item.status} /></td>
                        <td>{item.latency_ms}</td>
                        <td>{item.availability_pct}</td>
                        <td>{item.error_rate_pct}</td>
                        <td>{item.active_users}</td>
                        {isAdmin && (
                          <td>
                            <button className="danger-button" onClick={() => deleteExperience(item.endpoint_id)}>Delete</button>
                          </td>
                        )}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {page === "security" && (
        <div className="two-column">
          <Panel title="Create Security Event">
            <form className="form-stack" onSubmit={submitSecurity}>
              <input value={securityForm.event_id} onChange={(e) => setSecurityForm({ ...securityForm, event_id: e.target.value })} placeholder="Event ID" />
              <input value={securityForm.title} onChange={(e) => setSecurityForm({ ...securityForm, title: e.target.value })} placeholder="Title" />
              <select value={securityForm.source} onChange={(e) => setSecurityForm({ ...securityForm, source: e.target.value })}>
                {(securityMeta.sources || ["identity"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={securityForm.severity} onChange={(e) => setSecurityForm({ ...securityForm, severity: e.target.value })}>
                {(securityMeta.severities || ["medium"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={securityForm.region} onChange={(e) => setSecurityForm({ ...securityForm, region: e.target.value })}>
                {(securityMeta.regions || ["us-east"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={securityForm.status} onChange={(e) => setSecurityForm({ ...securityForm, status: e.target.value })}>
                {(securityMeta.statuses || ["open"]).map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <input value={securityForm.asset_id} onChange={(e) => setSecurityForm({ ...securityForm, asset_id: e.target.value })} placeholder="Asset ID" />
              <input value={securityForm.correlation_key} onChange={(e) => setSecurityForm({ ...securityForm, correlation_key: e.target.value })} placeholder="Correlation Key" />
              <textarea rows="5" value={securityForm.description} onChange={(e) => setSecurityForm({ ...securityForm, description: e.target.value })} placeholder="Description" />
              <button type="submit" disabled={!canEdit || loading}>Create Event</button>
            </form>
            <MessageBanner text={securityMessage} />
          </Panel>

          <Panel title="Security Events">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Title</th>
                    <th>Source</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Asset</th>
                    {isAdmin && <th>Action</th>}
                  </tr>
                </thead>
                <tbody>
                  {securityEvents.length === 0 ? (
                    <EmptyTableRow colSpan={isAdmin ? 7 : 6} title="No security events" detail="Create or ingest a security event to begin correlation against assets and incidents." />
                  ) : (
                    securityEvents.map((item) => (
                      <tr key={item.event_id}>
                        <td>{item.event_id}</td>
                        <td>{item.title}</td>
                        <td>{item.source}</td>
                        <td><StatusBadge value={item.severity} /></td>
                        <td><StatusBadge value={item.status} /></td>
                        <td>{item.asset_id}</td>
                        {isAdmin && (
                          <td>
                            <button className="danger-button" onClick={() => deleteSecurity(item.event_id)}>Delete</button>
                          </td>
                        )}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {page === "operations" && (
        <Panel title="Operations Activity">
          <div className="toolbar">
            <input value={opsSearch} onChange={(e) => setOpsSearch(e.target.value)} placeholder="Search actor, service, action, resource, or details" />
            <select value={opsServiceFilter} onChange={(e) => setOpsServiceFilter(e.target.value)}>
              <option value="all">All services</option>
              {serviceOptions.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <select value={opsActionFilter} onChange={(e) => setOpsActionFilter(e.target.value)}>
              <option value="all">All actions</option>
              {actionOptions.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <select value={opsActorFilter} onChange={(e) => setOpsActorFilter(e.target.value)}>
              <option value="all">All actors</option>
              {actorOptions.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <button onClick={() => loadData().catch((err) => handleApiError(err))}>Refresh</button>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Service</th>
                  <th>Actor</th>
                  <th>Role</th>
                  <th>Action</th>
                  <th>Resource Type</th>
                  <th>Resource ID</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {filteredAudit.length === 0 ? (
                  <EmptyTableRow colSpan={8} title="No matching activity" detail="Try clearing filters or perform a new action to generate audit events." />
                ) : (
                  filteredAudit.map((item) => (
                    <tr key={`${item.service}-${item.id}`}>
                      <td>{item.timestamp}</td>
                      <td>{item.service}</td>
                      <td>{item.actor}</td>
                      <td>{item.role}</td>
                      <td><StatusBadge value={item.action} /></td>
                      <td>{item.resource_type}</td>
                      <td>{item.resource_id}</td>
                      <td>{item.details}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </div>
  );
}
