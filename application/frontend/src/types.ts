export type Runtime = { mode: 'local' | 'cloud'; apiBase: string; localToken?: string; authority?: string; clientId?: string; redirectUri?: string; domain?: string };
export type Config = { accounts: string[]; regions: string[]; data_source: string };
export type Finding = { finding_id: string; title: string; account_id: string; region: string; source: string; severity: string; status: string; workflow_status: string; updated_at: string; resources: {id: string; type: string}[]; control_id: string | null; compliance_status: string | null; risk: { score: number; minimum: number; maximum: number; uncertain: boolean; classification: string; factors: Record<string,{value: number | null; provenance: string}> } };
export type Page = {items: Finding[]; next_cursor: string | null; data_source: string};
export type Posture = {score: number | null; coverage: number | null; passed: number; failed: number; unknown: number; stale: number; suppressed: number; applicable: number; evaluated: number};
