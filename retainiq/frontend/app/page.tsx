"use client";

import { useCallback, useEffect, useState, useSyncExternalStore, type FormEvent, type ReactNode } from "react";
import { Activity, ArrowDownToLine, ArrowLeft, ArrowRight, BarChart3, Bot, CircleHelp, ClipboardList, Globe2, HeartPulse, LayoutDashboard, LogOut, Menu, MessageSquare, Moon, Plug, Settings2, Sun, Target, TrendingUp, Users } from "lucide-react";
import { Cohorts, HealthDistribution, Metric, RevenueChart } from "@/components/analytics";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { download, metrics, value } from "@/lib/format";
import type { Account, Advice, Api, Audit, Feedback, Overview, Playbooks, Prediction, Profile, Settings, Task, User } from "@/lib/types";

const navigation = [
  ["Overview", "Vue d’ensemble", LayoutDashboard], ["Customers", "Clients", Users],
  ["Customer Health", "Santé des clients", HeartPulse], ["Churn Intelligence", "Analyse de l’attrition", TrendingUp],
  ["Onboarding", "Intégration", Target], ["Retention Playbooks", "Plans de rétention", ClipboardList],
  ["Voice of the Customer", "Voix du client", MessageSquare], ["AI Copilot", "Copilote IA", Bot],
  ["Reports", "Rapports", BarChart3], ["Integrations", "Intégrations", Plug], ["Settings", "Paramètres", Settings2],
] as const;
type Page = typeof navigation[number][0];
const months = Array.from({length: 10}, (_, i) => `2026-${String(i + 1).padStart(2, "0")}`);
const segments = ["Enterprise", "Growth", "Small business"];
const bands = ["At risk", "Watch", "Healthy"];
const labels: Record<string, string> = {
  usage: "Product usage", recency: "Login recency", onboarding: "Onboarding",
  purchases: "Purchase activity", subscription: "Subscription status", failures: "Payment failures",
  tickets: "Support volume", escalations: "Escalations", csat: "Satisfaction", trend: "Engagement trend",
  registered: "Registered", configured: "Configured", activated: "Activated", repeat: "Repeat usage",
};

async function request<T>(token: string, route: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api${route}`, {
    method, headers: {"Content-Type": "application/json", ...(token ? {Authorization: `Bearer ${token}`} : {})},
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the submitted values.");
  return data as T;
}

function useResource<T>(load: () => Promise<T>) {
  const [state, setState] = useState<{data?: T; error?: string}>({});
  useEffect(() => {
    let current = true;
    load().then(data => { if (current) setState({data}); })
      .catch(error => { if (current) setState({error: error.message}); });
    return () => { current = false; };
  }, [load]);
  return state;
}

function Load<T>({state, children}: {state: {data?: T; error?: string}; children: (data: T) => ReactNode}) {
  if (state.error) return <Card role="alert">{state.error}</Card>;
  if (!state.data) return <Card role="status">Loading workspace…</Card>;
  return children(state.data);
}

function Badge({band}: {band: string}) {
  return <span className={`band ${band.toLowerCase().replace(" ", "-")}`}><i/>{band}</span>;
}

function Select({label, value: selected, values, onChange}: {
  label: string; value: string; values: [string, string][]; onChange: (value: string) => void;
}) {
  return <label className="field"><span>{label}</span><select value={selected} onChange={e => onChange(e.target.value)}>
    {values.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
  </select></label>;
}

function Filters({month, segment, model, setMonth, setSegment, setModel, french}: {
  month: string; segment: string; model: string; setMonth: (v: string) => void;
  setSegment: (v: string) => void; setModel: (v: string) => void; french: boolean;
}) {
  return <div className="filters">
    <Select label={french ? "Période" : "Reporting month"} value={month} values={months.map(m => [m, m])} onChange={setMonth}/>
    <Select label="Segment" value={segment} values={[["", french ? "Tous les segments" : "All segments"], ...segments.map((s): [string,string] => [s,s])]} onChange={setSegment}/>
    <Select label={french ? "Modèle" : "Business model"} value={model}
      values={[["", french ? "Tous les modèles" : "All business models"], ["subscription", french ? "Abonnement" : "Subscription"], ["marketplace", "Marketplace"]]} onChange={setModel}/>
  </div>;
}

type Weekly = {from: string; to: string; tickets: number; cancellations: number; milestones: number; open_tasks: number; recommendation: string};

function WeeklyReport({api}: {api: Api}) {
  const load = useCallback(() => api<Weekly>("/reports/weekly"), [api]);
  const result = useResource(load);
  return <Load state={result}>{report => <Card><h2>Weekly leadership brief</h2>
    <p>{report.from} through {report.to}</p><p>{report.tickets} support tickets · {report.cancellations} cancellations · {report.milestones} milestones · {report.open_tasks} open tasks</p>
    <p><strong>Suggested next step</strong> {report.recommendation}</p></Card>}</Load>;
}

function OverviewPage({api, french, page, navigate}: {api: Api; french: boolean; page: Page; navigate: (p: Page) => void}) {
  const [month, setMonth] = useState("2026-10");
  const [segment, setSegment] = useState("");
  const [model, setModel] = useState("");
  const load = useCallback(() => api<Overview>(`/overview?month=${month}&segment=${encodeURIComponent(segment)}&model=${model}`), [api, month, segment, model]);
  const result = useResource(load);
  const onb = page === "Onboarding";
  const reports = page === "Reports";
  return <>
    <div className="toolbar"><Filters {...{month, segment, model, setMonth, setSegment, setModel, french}}/>
      {result.data && <Button variant="outline" onClick={() => download("retainiq-metrics.csv", [["Metric", "Value", "Definition"],
        ...Object.entries(result.data!.metrics).map(([key, number]) => [metrics[key][0], String(number ?? ""), result.data!.definitions[key]])])}><ArrowDownToLine size={16}/>{french ? "Exporter" : "Export metrics"}</Button>}
    </div>
    <Load state={result}>{data => onb ? <>
      <div className="metrics">{["completion", "ttfv", "repeat"].map(id => <Metric key={id} id={id} amount={data.metrics[id]} definition={data.definitions[id]} french={french}/>)}</div>
      <Card><h2>{french ? "Parcours d’activation" : "Activation journey"}</h2><p>Unique accounts with each recorded milestone by {month}.</p>
        {Object.entries(data.funnel).map(([stage, count]) => <div className="bar-row" key={stage}><span>{labels[stage]}</span><progress max={data.funnel.registered || 1} value={count}/><strong>{count}</strong></div>)}
        <Button variant="outline" onClick={() => navigate("Customers")}>Review accounts <ArrowRight size={16}/></Button></Card>
    </> : reports ? <>
      <WeeklyReport api={api}/>
      <Cohorts data={data} french={french}/>
      <Card><h2>Metric definitions</h2><dl className="definitions">{Object.entries(data.definitions).map(([key, definition]) => <div key={key}><dt>{metrics[key][french ? 1 : 0]}</dt><dd>{definition}</dd></div>)}</dl></Card>
    </> : <>
      <div className="metrics spotlight">{["customers", "mrr", "nrr", "risk"].map(id => <Metric key={id} id={id} amount={data.metrics[id]} definition={data.definitions[id]} french={french}/>)}</div>
      <div className="dashboard-grid"><RevenueChart data={data.trend} french={french}/><div className="stack"><HealthDistribution data={data.health} french={french}/>
        <Card className="review-card"><h2>{french ? "Comptes à examiner" : "Account review"}</h2><p>{french ? "Examinez les facteurs de risque et choisissez une action." : "Inspect the signals behind churn risk and choose the next action."}</p><Button variant="outline" onClick={() => navigate("Churn Intelligence")}>{french ? "Voir le risque" : "Review churn risk"}<ArrowRight size={16}/></Button></Card></div></div>
      <h2 className="section-title">{french ? "Indicateurs complémentaires" : "Performance indicators"}</h2>
      <div className="metrics">{Object.keys(data.metrics).filter(key => !["customers", "mrr", "nrr", "risk"].includes(key)).map(id => <Metric key={id} id={id} amount={data.metrics[id]} definition={data.definitions[id]} french={french}/>)}</div>
      <Cohorts data={data} french={french}/>
    </>}</Load>
  </>;
}

function Directory({api, page, open, french}: {api: Api; page: Page; open: (id: string) => void; french: boolean}) {
  const [q, setQ] = useState("");
  const [segment, setSegment] = useState("");
  const [band, setBand] = useState(page === "Customer Health" ? "At risk" : "");
  const [activation, setActivation] = useState("");
  const [risk, setRisk] = useState(page === "Churn Intelligence" ? ".3" : "0");
  const [revenue, setRevenue] = useState("0");
  const [limit, setLimit] = useState(20);
  const load = useCallback(() => api<Account[]>(`/accounts?${new URLSearchParams({
    q, segment, band, activation, min_risk: risk || "0", min_mrr: revenue || "0",
  })}`), [api, q, segment, band, activation, risk, revenue]);
  const result = useResource(load);
  return <>
    {page === "Churn Intelligence" && <Card><h2>30-day risk model</h2><p>Calibrated prediction from synthetic engagement and support signals. Open an account to compare the top factors against the training reference.</p></Card>}
    <Card><div className="filters wrap">
      <label className="field"><span>{french ? "Rechercher" : "Search accounts"}</span><input value={q} placeholder={french ? "Nom ou identifiant" : "Name or account ID"} onChange={e => setQ(e.target.value)}/></label>
      <Select label="Segment" value={segment} values={[["","All segments"], ...segments.map((s): [string,string] => [s,s])]} onChange={setSegment}/>
      <Select label="Health band" value={band} values={[["","All bands"], ...bands.map((s): [string,string] => [s,s])]} onChange={setBand}/>
      <Select label="Activation" value={activation} values={[["","All stages"], ["complete","Complete"], ["incomplete","Incomplete"]]} onChange={setActivation}/>
      <Select label="Minimum risk" value={risk} values={[["0","Any"], [".15","15%"], [".3","30%"], [".5","50%"]]} onChange={setRisk}/>
      <label className="field compact"><span>Minimum MRR</span><input type="number" min={0} value={revenue} onChange={e => setRevenue(e.target.value)}/></label>
    </div></Card>
    <Load state={result}>{rows => <Card><header><div><h2>{french ? "Répertoire des clients" : "Account directory"}</h2><p>{rows.length} matching accounts · ordered by predicted risk</p></div></header>
      {rows.length ? <div className="table-scroll"><table><thead><tr><th>Account</th><th>Segment</th><th>Health</th><th>Churn risk</th><th>MRR</th><th>Owner</th></tr></thead>
        <tbody>{rows.slice(0,limit).map(row => <tr key={row.id}><td><button className="text-button" onClick={() => open(row.id)}>{row.name}</button><small>{row.id} · {row.model}</small></td>
          <td>{row.segment}</td><td><Badge band={row.health.band}/> <small>{row.health.score}/100</small></td>
          <td>{value(row.churn_probability, "ratio")}</td><td>{value(row.mrr, "currency")}</td><td>{row.owner}</td></tr>)}</tbody></table></div>
        : <p>No accounts match these filters.</p>}
      {rows.length > limit && <Button variant="outline" onClick={() => setLimit(limit + 20)}>Show more accounts</Button>}
    </Card>}</Load>
  </>;
}

function ProfilePage({id, api, user, back, navigate}: {id: string; api: Api; user: User; back: () => void; navigate: (p: Page) => void}) {
  const [revision, refresh] = useState(0);
  const [note, setNote] = useState("");
  const [status, setStatus] = useState("");
  const load = useCallback(() => api<Profile>(`/accounts/${id}?refresh=${revision}`), [id, api, revision]);
  const predict = useCallback(() => api<Prediction>(`/accounts/${id}/prediction`), [id, api]);
  const result = useResource(load);
  const prediction = useResource(predict);
  async function write(path: string, body: unknown, message: string) {
    setStatus("");
    try {
      const answer = await api<{duplicate?: boolean}>(`/accounts/${id}/${path}`, "POST", body);
      setStatus(answer.duplicate ? "This playbook already has a task for the period." : message);
      if (path === "notes") setNote("");
      refresh(n => n + 1);
    } catch (error) { setStatus((error as Error).message); }
  }
  return <><Button variant="ghost" onClick={back}><ArrowLeft size={16}/>Back to directory</Button>
    <Load state={result}>{account => <>
      <Card className="profile-banner"><div><p>{account.id} · {account.segment} · {account.model}</p><h2>{account.name}</h2><p>Owner {account.owner} · Joined {account.acquired}</p></div><Badge band={account.health.band}/></Card>
      <div className="metrics"><Card className="metric"><p>Health score</p><strong>{account.health.score}/100</strong></Card>
        <Card className="metric"><p>Estimated churn risk</p><strong>{value(account.churn_probability,"ratio")}</strong></Card>
        <Card className="metric"><p>Subscription MRR</p><strong>{value(account.mrr,"currency")}</strong></Card></div>
      <div className="two">
        <Card><h2>Health contributions</h2><p>Weighted points earned toward the 100-point health score.</p>
          <dl className="definitions">{Object.entries(account.health.contributions).map(([key, amount]) => <div key={key}><dt>{labels[key]}</dt><dd>{amount} pts</dd></div>)}</dl></Card>
        <Card><h2>Churn drivers</h2><Load state={prediction}>{data => <><p>Change in risk versus a training-median substitution, one feature at a time.</p>
          <dl className="definitions">{data.drivers.map(row => <div key={row.factor}><dt>{labels[row.factor]}</dt><dd>{row.delta > 0 ? "+" : ""}{value(row.delta * 100)} pp</dd></div>)}</dl></>}</Load></Card>
      </div>
      <Card><header><div><h2>Recommended playbooks</h2><p>Triggered by current account signals. Staff launches create only internal tasks.</p></div><Button variant="outline" onClick={() => navigate("Retention Playbooks")}>View tasks</Button></header>
        <div className="button-row">{account.playbooks.map(key => <Button key={key} variant="outline" disabled={user.read_only} onClick={() => write("playbooks", {playbook: key}, "Playbook task created.")}>Launch {key}</Button>)}</div>
        {!account.playbooks.length && <p>No triggers match.</p>}{user.read_only && <p>Use a CSM session to launch a task.</p>}</Card>
      <Card><h2>Usage and revenue history</h2><div className="table-scroll"><table><thead><tr>{["Period","Usage","MRR","Purchases","Marketplace revenue"].map(label => <th key={label}>{label}</th>)}</tr></thead>
        <tbody>{account.history.map(row => <tr key={row.month}><td>{row.month}</td><td>{row.usage}</td><td>{value(row.mrr,"currency")}</td><td>{row.purchases}</td><td>{value(row.transaction_revenue,"currency")}</td></tr>)}</tbody></table></div></Card>
      <Card><h2>Interaction timeline</h2><ul className="timeline">{account.events.map(event => <li key={event.id}><strong>{event.kind} · {event.occurred}</strong><p>{String(event.payload.text ?? event.payload.stage ?? event.payload.reason ?? (event.kind === "feedback" ? `CSAT ${event.payload.csat}/5 · NPS response ${event.payload.nps}/10` : event.provider ?? ""))}</p></li>)}</ul>
        {!user.read_only && <form onSubmit={e => {e.preventDefault(); void write("notes",{text: note},"Internal note added.");}}>
          <label className="field"><span>Internal note</span><textarea required maxLength={1000} value={note} onChange={e => setNote(e.target.value)}/></label><Button>Add note</Button></form>}</Card>
      {status && <p className="notice" role="status">{status}</p>}
    </>}</Load></>;
}

function TaskEditor({task, api, readonly, refresh}: {task: Task; api: Api; readonly: boolean; refresh: () => void}) {
  const [status, setStatus] = useState(task.status);
  const [outcome, setOutcome] = useState(task.outcome);
  const [message, setMessage] = useState("");
  async function save(event: FormEvent) {
    event.preventDefault();
    try { await api(`/tasks/${task.id}`, "PATCH", {status,outcome}); setMessage("Saved"); refresh(); }
    catch (error) { setMessage((error as Error).message); }
  }
  return <form className="task" onSubmit={save}><div><strong>{task.playbook} · {task.account_id}</strong><p>{task.owner} · {task.priority} · due {task.due}</p></div>
    <Select label="Task status" value={status} values={[["open","Open"],["in_progress","In progress"],["completed","Completed"]]} onChange={setStatus}/>
    <label className="field"><span>Outcome</span><input maxLength={1000} value={outcome} onChange={e => setOutcome(e.target.value)} readOnly={readonly}/></label>
    {!readonly && <Button>Save task</Button>}{message && <p role="status">{message}</p>}</form>;
}

function PlaybookPage({api, user, navigate}: {api: Api; user: User; navigate: (p: Page) => void}) {
  const [revision, refresh] = useState(0);
  const load = useCallback(() => api<Playbooks>(`/playbooks?refresh=${revision}`), [api,revision]);
  const result = useResource(load);
  return <Load state={result}>{data => <>
    <Card><header><h2>Tracked tasks</h2><Button variant="outline" onClick={() => navigate("Customers")}>Find an account</Button></header>
      {data.tasks.length ? data.tasks.map(task => <TaskEditor key={task.id} task={task} api={api} readonly={user.read_only} refresh={() => refresh(n => n + 1)}/>) : <p>No tasks created. Open an account to see matching playbooks.</p>}</Card>
    <div className="two">{data.catalog.map(item => <Card key={item.key}><h2>{item.name}</h2><p>{item.action}</p><span className="tag">{item.enabled ? item.priority : "Disabled"}</span></Card>)}</div>
  </>}</Load>;
}

function FeedbackPage({api, user}: {api: Api; user: User}) {
  const [revision, refresh] = useState(0);
  const [message, setMessage] = useState("");
  const load = useCallback(() => api<Feedback>(`/feedback?refresh=${revision}`), [api,revision]);
  const result = useResource(load);
  async function edit(id: string, category: string) {
    try { await api(`/feedback/${id}`, "PATCH", {category}); refresh(n => n + 1); setMessage("Category updated"); }
    catch (error) { setMessage((error as Error).message); }
  }
  return <Load state={result}>{data => <>
    <div className="two"><Card><h2>Complaint themes</h2><p>{data.recommendation}</p>
      <table><thead><tr><th>Theme</th><th>Frequency</th><th>Associated MRR</th></tr></thead><tbody>{data.issues.map(issue => <tr key={issue.category}><td>{issue.category}</td><td>{issue.count}</td><td>{value(issue.associated_mrr,"currency")}</td></tr>)}</tbody></table></Card>
      <Card><h2>Refund and cancellation reasons</h2><dl className="definitions">{Object.entries(data.reasons).map(([reason,count]) => <div key={reason}><dt>{reason}</dt><dd>{count}</dd></div>)}</dl>
        <h2>Sentiment by month</h2>{Object.entries(data.sentiment).sort().map(([month,counts]) => <p key={month}>{month} · {Object.entries(counts).map(([label,n]) => `${label}: ${n}`).join(" · ")}</p>)}</Card></div>
    <Card><h2>Recent tickets</h2><p>Initial categories use keyword rules. Staff edits are logged.</p>{message && <p role="status">{message}</p>}
      <div className="table-scroll"><table><thead><tr><th>Account</th><th>Message</th><th>Category</th><th>Source</th></tr></thead><tbody>{data.tickets.map(ticket => <tr key={ticket.id}><td>{ticket.account}</td><td>{ticket.payload.text}</td>
        <td>{user.read_only ? ticket.payload.category : <select aria-label={`Category for ${ticket.account}`} value={String(ticket.payload.category)} onChange={e => edit(ticket.id,e.target.value)}>
          {["Access","Billing","Integration","Onboarding","Performance","Other"].map(category => <option key={category}>{category}</option>)}</select>}</td><td>{ticket.payload.classification ?? "Keyword rules"}</td></tr>)}</tbody></table></div></Card>
  </>}</Load>;
}

function Copilot({api}: {api: Api}) {
  const load = useCallback(() => api<Account[]>("/accounts"), [api]);
  const result = useResource(load);
  const [id, setId] = useState("");
  const [advice, setAdvice] = useState<Advice>();
  const [draft,setDraft] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [approved,setApproved] = useState(false);
  async function generate(accountId: string) {
    setBusy(true); setMessage(""); setAdvice(undefined); setApproved(false);
    try { const answer = await api<Advice>(`/copilot/${accountId}`,"POST"); setAdvice(answer); setDraft(answer.generated.email_draft); }
    catch (error) {setMessage((error as Error).message);}
    finally {setBusy(false);}
  }
  return <Load state={result}>{accounts => <>
    <Card><h2>Prepare an account briefing</h2><p>Review an account summary, recommended actions, and a draft email before using them in your own workflow.</p>
      <div className="filters"><Select label="Account" value={id || accounts[0]?.id || ""} values={accounts.map(account => [account.id,account.name])} onChange={setId}/>
        <Button disabled={busy || !accounts.length} onClick={() => generate(id || accounts[0].id)}>{busy ? "Generating…" : "Generate briefing"}</Button></div>{message && <p role="alert">{message}</p>}</Card>
    {advice && <><div className="two"><Card><h2>Verified account context</h2><p>{advice.verified.name} · {advice.verified.score}/100 · {advice.verified.band}</p><p>{value(advice.verified.mrr,"currency")} MRR</p><p>{advice.verified.topics.join(", ")}</p></Card>
      <Card><h2>Suggested briefing</h2><p>{advice.provider} · human review required</p><p>{advice.generated.summary}</p><ul>{advice.generated.actions.map((action,i) => <li key={i}>{action}</li>)}</ul><p>{advice.generated.executive_brief}</p></Card></div>
      <Card><h2>Email draft</h2><label className="field"><span>Editable draft</span><textarea value={draft} rows={4} onChange={e => {setDraft(e.target.value);setApproved(false);}}/></label>
        <label className="checkbox"><input type="checkbox" checked={approved} onChange={e => setApproved(e.target.checked)}/> I reviewed this draft for accuracy.</label>
        <Button disabled={!approved || !draft.trim()} onClick={() => {
          const url = URL.createObjectURL(new Blob([draft], {type: "text/plain"}));
          const anchor = document.createElement("a"); anchor.href = url; anchor.download = "retainiq-draft.txt"; anchor.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
        }}>Download reviewed draft</Button></Card></>}
  </>}</Load>;
}

const defaultCsv = "provider,external_id,account_id,kind,occurred,message\nintercom,example-001,A-0001,ticket,2026-10-31,Login access issue";
function Integrations({api, user}: {api: Api; user: User}) {
  const [csv,setCsv] = useState(defaultCsv);
  const [json,setJson] = useState(JSON.stringify({
    provider:"stripe", external_id:"example-002", account_id:"A-0001",
    kind:"payment_failed", occurred:"2026-10-31", message:"Payment failed in mock provider",
  }, null, 2));
  const [message,setMessage] = useState("");
  async function submit(path: string, event: FormEvent) {
    event.preventDefault();
    try {const answer = await api<Record<string, unknown>>(`/integrations/${path}`,"POST",path === "csv" ? {csv} : JSON.parse(json));
      setMessage(Object.entries(answer).map(([key,result]) => `${key}: ${result}`).join(" · "));}
    catch (error) {setMessage((error as Error).message);}
  }
  return <>
    <Card><h2>Simulated event adapters</h2><p>HubSpot · Salesforce · Intercom · Stripe · Jira</p><p>Submit synthetic events using the shared adapter schema. Repeated provider event IDs are deduplicated.</p></Card>
    <div className="two"><Card><h2>JSON event</h2><form onSubmit={e => submit("events",e)}><label className="field"><span>Event JSON</span><textarea rows={9} value={json} onChange={e => setJson(e.target.value)}/></label><Button disabled={user.read_only}>Ingest example event</Button></form></Card>
      <Card><h2>CSV import</h2><form onSubmit={e => submit("csv",e)}><label className="field"><span>Event CSV</span><textarea rows={9} value={csv} onChange={e => setCsv(e.target.value)}/></label>
        <label className="field"><span>Load CSV file</span><input type="file" accept=".csv,text/csv" onChange={async e => {const file = e.target.files?.[0]; if (file && file.size <= 100000) setCsv(await file.text()); else if (file) setMessage("Choose a CSV below 100 KB.");}}/></label><Button disabled={user.read_only}>Import events</Button></form></Card></div>
    {user.read_only && <Card>This session can inspect examples. Sign in as a CSM to ingest them.</Card>}
    {message && <p role="status" className="notice">{message}</p>}
  </>;
}

function SettingsEditor({initial, api, user}: {initial: Settings; api: Api; user: User}) {
  const [config,setConfig] = useState(initial);
  const [message,setMessage] = useState("");
  const [audit,setAudit] = useState<Audit[]>();
  const enabled = user.role === "admin" && !user.read_only;
  async function save(event: FormEvent) {
    event.preventDefault();
    try { await api("/settings","PUT",config); setMessage("Settings saved"); }
    catch (error) {setMessage((error as Error).message);}
  }
  async function loadAudit() {
    try {setAudit(await api<Audit[]>("/audit"));}
    catch (error) {setMessage((error as Error).message);}
  }
  return <>
    <Card><h2>Health score settings</h2><p>{enabled ? "Weights are normalized for each business model." : "Only administrators can change scoring and workflow settings."}</p>
      <form onSubmit={save}><fieldset disabled={!enabled}><div className="settings-grid">
        {Object.entries(config.weights).map(([key,weight]) => <label className="field" key={key}><span>{labels[key]}</span><input type="number" min={1} max={100} required value={weight} onChange={e => setConfig({...config,weights:{...config.weights,[key]:Number(e.target.value)}})}/></label>)}
        <label className="field"><span>At-risk threshold</span><input required type="number" min={1} max={98} value={config.at_risk} onChange={e => setConfig({...config,at_risk:Number(e.target.value)})}/></label>
        <label className="field"><span>Healthy threshold</span><input required type="number" min={2} max={99} value={config.healthy} onChange={e => setConfig({...config,healthy:Number(e.target.value)})}/></label>
      </div><h2>Onboarding sequence</h2><p>Registration and activation are required. Choose optional stages.</p>
        {["configured","repeat"].map(stage => <label className="checkbox" key={stage}><input type="checkbox" checked={config.milestones.includes(stage)} onChange={e => {
          const next = new Set(config.milestones);
          if (e.target.checked) next.add(stage); else next.delete(stage);
          setConfig({...config,milestones:["registered","configured","activated","repeat"].filter(key => next.has(key))});
        }}/>{labels[stage]}</label>)}
        <h2>Playbook triggers</h2>{["onboarding","engagement","high-value","payments","technical","cancellation","win-back","activation","repeat"].map(key =>
          <label className="checkbox" key={key}><input type="checkbox" checked={config.playbooks[key] ?? true} onChange={e => setConfig({...config,playbooks:{...config.playbooks,[key]:e.target.checked}})}/>{key}</label>)}
      </fieldset>{enabled && <Button>Save settings</Button>}</form>{message && <p role="status">{message}</p>}</Card>
    {enabled && <Card><header><h2>Audit log</h2><Button variant="outline" onClick={loadAudit}>Refresh audit log</Button></header>
      {audit?.map((event,i) => <p key={i}>{event.occurred} · {event.actor} · {event.action} · {event.target}</p>)}</Card>}
  </>;
}

function SettingsPage({api, user}: {api: Api; user: User}) {
  const load = useCallback(() => api<Settings>("/settings"), [api]);
  const result = useResource(load);
  return <Load state={result}>{config => <SettingsEditor initial={config} api={api} user={user}/>}</Load>;
}

const descriptions: Record<Page, [string,string]> = {
  "Overview": ["Monitor portfolio performance, adoption, and renewal risk.", "Suivez la performance, l’adoption et le risque de renouvellement."],
  "Customers": ["Search your portfolio and investigate an account.", "Recherchez et examinez un compte."],
  "Customer Health": ["Investigate engagement, onboarding, and support signals.", "Analysez les signaux d’engagement, d’intégration et de soutien."],
  "Churn Intelligence": ["Prioritize accounts for a closer look using synthetic model predictions.", "Priorisez les comptes à examiner à partir de prédictions synthétiques."],
  "Onboarding": ["Track customer progress from registration to repeat usage.", "Suivez le parcours de l’inscription à l’usage répété."],
  "Retention Playbooks": ["Review triggers and track internal retention tasks.", "Consultez les déclencheurs et suivez les tâches de rétention."],
  "Voice of the Customer": ["Understand recurring complaints and review ticket categories.", "Analysez les plaintes et révisez les catégories de billets."],
  "AI Copilot": ["Prepare account briefings and outreach drafts for staff review.", "Préparez des sommaires de compte et des brouillons à réviser."],
  "Reports": ["Explore cohort retention and export calculated metrics.", "Explorez la rétention par cohorte et exportez les indicateurs."],
  "Integrations": ["Validate and import synthetic provider events.", "Validez et importez des événements simulés."],
  "Settings": ["Configure scoring and review administrative activity.", "Configurez la notation et révisez l’activité administrative."],
};

const subscribeHydration = () => () => {};

export default function Home() {
  const hydrated = useSyncExternalStore(subscribeHydration, () => true, () => false);
  const [auth,setAuth] = useState<{token: string; user: User}>();
  const [page,setPage] = useState<Page>("Overview");
  const [profile,setProfile] = useState("");
  const [french,setFrench] = useState(false);
  const [dark,setDark] = useState(false);
  const [mobile,setMobile] = useState(false);
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  const api = useCallback<Api>((path, method, body) => request(auth?.token ?? "",path,method,body), [auth]);
  const t = (en: string, fr: string) => french ? fr : en;
  useEffect(() => { document.documentElement.lang = french ? "fr-CA" : "en"; }, [french]);
  function navigate(destination: Page) {setPage(destination);setProfile("");setMobile(false);window.scrollTo(0,0);}
  async function signIn(address: string, secret: string) {
    setBusy(true);setError("");
    try {setAuth(await request("", "/auth/login", "POST", {email:address,password:secret}));setPassword("");navigate("Overview");}
    catch (failure) {setError((failure as Error).message);}
    finally {setBusy(false);}
  }
  async function signOut() {
    try {await api("/auth/logout","POST");} catch { /* The local token is discarded either way. */ }
    setAuth(undefined);navigate("Overview");
  }
  if (!auth) return <div className="login" data-theme={dark ? "dark" : "light"}>
    <main className="login-card"><div className="brand"><span><Activity size={23}/></span>RetainIQ</div>
      <h1>Customer success intelligence</h1><p>Explore churn risk, customer health, and retention workflows using fictional SaaS and marketplace accounts.</p>
      <Button disabled={busy || !hydrated} onClick={() => signIn("demo@retainiq.example","RetainIQ-demo-2026")}>Open read-only demo <ArrowRight size={17}/></Button>
      <details><summary>Sign in with a role</summary><form onSubmit={e => {e.preventDefault();void signIn(email,password);}}>
        <label className="field"><span>Email</span><input required type="email" autoComplete="username" value={email} onChange={e => setEmail(e.target.value)}/></label>
        <label className="field"><span>Password</span><input required type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)}/></label>
        <Button disabled={busy || !hydrated}>Sign in</Button></form></details>
      {error && <p role="alert">{error}</p>}
    </main></div>;
  const title = navigation.find(item => item[0] === page) ?? navigation[0];
  return <div className="shell" data-theme={dark ? "dark" : "light"}>
    <a className="skip" href="#workspace">Skip to workspace</a>
    <aside className={mobile ? "sidebar opened" : "sidebar"} id="main-navigation">
      <div className="brand"><span><Activity size={22}/></span>RetainIQ</div>
      <nav aria-label={t("Workspace","Espace de travail")}>{navigation.map(([en,fr,Icon]) => <button key={en} aria-current={page === en ? "page" : undefined} onClick={() => navigate(en)}><Icon size={17}/><span>{t(en,fr)}</span></button>)}</nav>
      <div className="sidebar-foot"><strong>{t("Portfolio demo","Démo portfolio")}</strong><span>{t("Synthetic customer data","Données clients fictives")}</span><a href="https://jadeenriquez.com" target="_blank" rel="noreferrer">Jade Paul Maël Enriquez <ArrowRight size={13}/></a></div>
    </aside>
    <div className="main">
      <div className="topbar"><Button className="menu-trigger" variant="ghost" aria-controls="main-navigation" aria-expanded={mobile} aria-label="Menu" onClick={() => setMobile(!mobile)}><Menu size={20}/></Button>
        <span className="breadcrumb">{t("Workspace","Espace")} <span>/</span> {t(title[0],title[1])}</span>
        <div className="top-actions"><span className="role">{auth.user.read_only ? t("Read-only demo","Démo en lecture seule") : auth.user.role.toUpperCase()}</span>
          <Button variant="ghost" onClick={() => setFrench(!french)} aria-label="Switch language"><Globe2 size={16}/>{french ? "EN" : "FR"}</Button>
          <Button variant="ghost" onClick={() => setDark(!dark)} aria-label={t("Toggle colour theme","Changer le thème")}>{dark ? <Sun size={18}/> : <Moon size={18}/>}</Button>
          <Button variant="ghost" onClick={signOut} aria-label={t("Sign out","Se déconnecter")}><LogOut size={17}/></Button></div>
      </div>
      <main id="workspace" className="workspace">
        <header className="page-header"><div><h1>{t(title[0],title[1])}</h1><p>{descriptions[page][french ? 1 : 0]}</p></div><details className="guide"><summary><CircleHelp size={16}/>{t("Demo guide","Guide de démo")}</summary><p>Open Churn Intelligence, select a customer, and compare the health breakdown with its churn drivers. A CSM can launch a matching playbook and record an outcome.</p></details></header>
        {profile ? <ProfilePage key={profile} id={profile} api={api} user={auth.user} back={() => setProfile("")} navigate={navigate}/> :
          page === "Overview" || page === "Onboarding" || page === "Reports" ? <OverviewPage key={page} {...{api,french,page,navigate}}/> :
          page === "Customers" || page === "Customer Health" || page === "Churn Intelligence" ? <Directory key={page} {...{api,page,french}} open={id => {setProfile(id);window.scrollTo(0,0);}}/> :
          page === "Retention Playbooks" ? <PlaybookPage api={api} user={auth.user} navigate={navigate}/> :
          page === "Voice of the Customer" ? <FeedbackPage api={api} user={auth.user}/> :
          page === "AI Copilot" ? <Copilot api={api}/> :
          page === "Integrations" ? <Integrations api={api} user={auth.user}/> : <SettingsPage api={api} user={auth.user}/>}
      </main>
    </div>
  </div>;
}
