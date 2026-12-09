export type User = {email: string; role: string; read_only: boolean};
export type Trend = {month: string; mrr: number; transactions: number; active: number};
export type Overview = {
  metrics: Record<string, number | null>; definitions: Record<string, string>; trend: Trend[];
  cohorts: {cohort: string; month: string; rate: number}[]; funnel: Record<string, number>;
  health: Record<string, number>;
};
export type Account = {
  id: string; name: string; segment: string; owner: string; model: string; acquired: string;
  churn_probability: number; mrr: number; active: boolean;
  features: Record<string, number | null>;
  health: {score: number; band: string; contributions: Record<string, number>};
};
export type AccountEvent = {
  id: string; kind: string; occurred: string; provider?: string;
  payload: Record<string, string | number | null>;
};
export type Profile = Account & {
  history: (Trend & {usage: number; purchases: number; transaction_revenue: number})[];
  events: AccountEvent[]; playbooks: string[];
};
export type Prediction = {probability: number; window_days: number; drivers: {factor: string; delta: number}[]};
export type Catalog = {key: string; name: string; action: string; priority: string; enabled: boolean};
export type Task = {
  id: string; account_id: string; playbook: string; owner: string;
  due: string; priority: string; status: string; outcome: string;
};
export type Playbooks = {catalog: Catalog[]; tasks: Task[]};
export type Feedback = {
  issues: {category: string; count: number; associated_mrr: number}[];
  reasons: Record<string, number>; sentiment: Record<string, Record<string, number>>;
  tickets: (AccountEvent & {account: string})[]; recommendation: string;
};
export type Advice = {
  verified: {name: string; score: number; band: string; mrr: number; topics: string[]};
  generated: {summary: string; complaints: string[]; actions: string[]; email_draft: string; executive_brief: string};
  provider: string; approval_required: boolean;
};
export type Settings = {
  weights: Record<string, number>; at_risk: number; healthy: number;
  milestones: string[]; playbooks: Record<string, boolean>;
};
export type Audit = {actor: string; action: string; target: string; occurred: string};
export type Api = <T>(path: string, method?: string, body?: unknown) => Promise<T>;
