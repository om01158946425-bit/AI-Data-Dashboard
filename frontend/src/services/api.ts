export interface Ingest {
  source_rows: number; valid_rows: number; rejected_rows: number;
  rejected_samples: { line: number; reason: string }[];
  encoding: string | null; delimiter: string | null; sheet: string | null; sheets: string[];
}
export interface Widget {
  id: string;
  type: "kpi" | "line" | "bar" | "donut" | "histogram" | "insight" | "table" | "columns";
  title: string;
  source?: { column?: string; category?: string; date?: string; agg?: string; freq?: string };
  scope?: string; text?: string | null;
  value?: number | null;
  secondary?: { label: string; value: number | null };
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  data?: any;
  groups?: number; excluded_rows?: number; total_rows?: number;
}
export interface ColumnDashboard { column: string; type: string; widgets: Widget[] }
export interface ProfileColumn { name: string; type: string; unique: number; missing?: number; outliers?: number; min?: number | string | null; max?: number | string | null; values?: string[] }
export interface FilterSpec { column: string; values?: string[]; min?: number; max?: number; date_from?: string; date_to?: string }
export interface FilteredResult { total_rows: number; filtered_rows: number; widgets: Widget[]; column_dashboards: ColumnDashboard[]; profile: AnalyzeResult["profile"] }
export interface AnalyzeResult {
  ingest: Ingest;
  profile: { rows: number; duplicates: number; missing_cells: number; columns?: ProfileColumn[] };
  widgets: Widget[];
  column_dashboards: ColumnDashboard[];
}
export interface User { id: string; email: string }
export interface Project { id: string; name: string; created_at: string }
export interface DatasetItem { id: string; filename: string; theme: string; rows: number; created_at: string }
export interface DashConfig { hidden: string[]; chartTypes: Record<string, string>; colors: { primary?: string | null; accent?: string | null } }
export interface CleanStep { op: string; column?: string; columns?: string[]; strategy?: string; value?: string; case?: string }
export interface CleanLogEntry { op: string; column?: string | null; rows?: number; cells?: number; strategy?: string }
export interface CleaningInfo { recipe: CleanStep[]; log: CleanLogEntry[]; rows_before: number; rows_after: number }
export interface CleanPreview { rows_before: number; rows_after: number; log: CleanLogEntry[]; duplicates: number; missing_cells: number }
export interface SavedDataset extends AnalyzeResult {
  id: string; filename: string; theme: string; config?: DashConfig; raw_profile?: AnalyzeResult["profile"]; cleaning?: CleaningInfo | null;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

const TOKEN_KEY = "dv-token";
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t: string | null) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let res: Response;
  try { res = await fetch(path, { ...init, headers }); }
  catch { throw new ApiError(0, "network"); }
  if (res.status === 401 && token) { setToken(null); window.dispatchEvent(new Event("dv-unauthorized")); }
  if (!res.ok) {
    let detail = "";
    try { const d = (await res.json()).detail; detail = typeof d === "string" ? d : ""; } catch { /* no body */ }
    throw new ApiError(res.status, detail);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}
const json = (method: string, body: unknown): RequestInit => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const form = (file: File, sheet?: string): RequestInit => {
  const fd = new FormData();
  fd.append("file", file);
  if (sheet) fd.append("sheet", sheet);
  return { method: "POST", body: fd };
};

export const analyze = (file: File, sheet?: string) => call<AnalyzeResult>("/api/analyze", form(file, sheet));
export const register = (email: string, password: string) => call<{ token: string; user: User }>("/api/auth/register", json("POST", { email, password }));
export const login = (email: string, password: string) => call<{ token: string; user: User }>("/api/auth/login", json("POST", { email, password }));
export const me = () => call<User>("/api/auth/me");
export const listProjects = () => call<Project[]>("/api/projects");
export const createProject = (name: string) => call<Project>("/api/projects", json("POST", { name }));
export const deleteProject = (id: string) => call<void>(`/api/projects/${id}`, { method: "DELETE" });
export const listDatasets = (pid: string) => call<DatasetItem[]>(`/api/projects/${pid}/datasets`);
export const uploadDataset = (pid: string, file: File, sheet?: string) => call<SavedDataset>(`/api/projects/${pid}/datasets`, form(file, sheet));
export const getDataset = (id: string) => call<SavedDataset>(`/api/datasets/${id}`);
export const setDatasetTheme = (id: string, theme: string) => call<{ id: string; theme: string }>(`/api/datasets/${id}/theme`, json("PUT", { theme }));

export const setDatasetConfig = (id: string, config: DashConfig) => call<DashConfig>(`/api/datasets/${id}/config`, json("PUT", config));

export interface ShareItem { id: string; created_at: string; expires_at: string | null; revoked: boolean }
export const createShare = (id: string, expiresDays: number | null) =>
  call<ShareItem & { token: string }>(`/api/datasets/${id}/share`, json("POST", { expires_days: expiresDays }));
export const listShares = (id: string) => call<ShareItem[]>(`/api/datasets/${id}/shares`);
export const revokeShare = (shareId: string) => call<void>(`/api/shares/${shareId}`, { method: "DELETE" });
export const getPublic = (token: string) => call<SavedDataset>(`/api/public/${encodeURIComponent(token)}`);

async function downloadBlob(path: string, filename: string): Promise<void> {
  let res: Response;
  try { res = await fetch(path, { headers: { Authorization: `Bearer ${getToken() ?? ""}` } }); }
  catch { throw new ApiError(0, "network"); }
  if (!res.ok) throw new ApiError(res.status, "");
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
}
const baseName = (f: string) => f.replace(/\.[^.]+$/, "");
export const downloadExcel = (id: string, filename: string) => downloadBlob(`/api/datasets/${id}/export.xlsx`, `${baseName(filename)}-export.xlsx`);
export const downloadReport = (id: string, lang: string, filename: string) =>
  downloadBlob(`/api/datasets/${id}/report?lang=${lang === "ar" ? "ar" : "en"}`, `${baseName(filename)}-report.html`);
export const previewClean = (id: string, recipe: CleanStep[]) => call<CleanPreview>(`/api/datasets/${id}/clean/preview`, json("POST", { recipe }));
export const applyClean = (id: string, recipe: CleanStep[]) => call<SavedDataset>(`/api/datasets/${id}/clean`, json("PUT", { recipe }));
export const revertClean = (id: string) => call<SavedDataset>(`/api/datasets/${id}/clean`, { method: "DELETE" });

export interface PlanInfo { id: string; max_projects: number | null; max_datasets: number | null; max_upload_mb: number; features: string[]; themes: number }
export const listPlans = () => call<PlanInfo[]>("/api/plans");
export const myPlan = () => call<{ plan: PlanInfo; usage: { projects: number; datasets: number } }>("/api/me/plan");

export interface DatasetOverview { id: string; filename: string; project_id: string; project_name: string; rows: number; theme: string; cleaned: boolean; created_at: string }
export interface ShareOverview extends ShareItem { dataset_id: string; filename: string; expired: boolean }
export const listAllDatasets = () => call<DatasetOverview[]>("/api/datasets");
export const listAllShares = () => call<ShareOverview[]>("/api/shares");
export const runFilters = (id: string, filters: FilterSpec[]) => call<FilteredResult>(`/api/datasets/${id}/dashboard`, json("POST", { filters }));

export interface RowsResult { total: number; page: number; page_size: number; columns: string[]; rows: unknown[][] }
export interface RowsQuery { filters: FilterSpec[]; search?: string; sort_by?: string; desc?: boolean; page: number; page_size: number }
export const fetchRows = (id: string, q: RowsQuery) => call<RowsResult>(`/api/datasets/${id}/rows`, json("POST", q));
