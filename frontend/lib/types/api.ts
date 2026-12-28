/**
 * TypeScript types for API responses
 */

// Common response types
export interface ApiResponse<T = any> {
    success?: boolean
    data?: T
    message?: string
    error?: string
}

// Phishing API Types
export interface PhishingScanRequest {
    url?: string
    email_content?: string
    type?: 'url' | 'email'
}

export interface PhishingScanResponse {
    is_phishing: boolean
    confidence: number
    threat_score: number
    explanation: string
    indicators: string[]
    malware_type?: string
}

// Malware API Types
export interface MalwareScanResponse {
    is_malware: boolean
    confidence: number
    threat_score: number
    malware_type?: string
    explanation: string
    indicators: string[]
    file_info?: {
        name: string
        size: number
        type: string
        sha256?: string
    }
}

// Network API Types
export interface NetworkAnalyzeRequest {
    source?: string
    payload: Record<string, any>
}

export type AnalysisStatus =
    | 'SECURE'
    | 'COMPLETE'
    | 'PARTIAL_ANALYSIS'
    | 'INSUFFICIENT_EVIDENCE'
    | 'FAIL_SUSPICIOUS'
    | 'invalid_input'

export interface NetworkAnalyzeResponse {
    threat_score: number | null
    confidence: number | null
    is_anomaly: boolean | null
    status?: AnalysisStatus
    explanation: string
    indicators: string[]
    validation_errors?: Record<string, any>
    model_version?: string
    feature_contract_version?: string
}

// Settings API Types
export interface ProfileData {
    displayName?: string
    email?: string
    phone?: string
    organization?: string
    role?: string
}

export interface SecuritySettings {
    twoFactorEnabled: boolean
    sessionTimeout: number
    loginAlerts: boolean
}

export interface NotificationPreferences {
    emailAlerts: boolean
    pushNotifications: boolean
    threatAlerts: boolean
    weeklyReport: boolean
}

// Dashboard API Types
export interface DashboardStats {
    totalThreats: number
    criticalAlerts: number
    resolvedToday: number
    activeMonitoring: number
    threatTrend: number
    systemHealth: number
}

// Chatbot API Types
export interface ChatRequest {
    message: string
    context?: string
}

export interface ChatResponse {
    response: string
    confidence?: number
}

// Error Types
export interface ApiError {
  message: string;
  status?: number;
  code?: string;
}

// --- Incident API Types - Phase 3D.2 & 3D.5 ---

export interface AttackChainStage {
  stage: string;
  reason?: string;
  timestamp?: string;
  event_id?: number;
  threat_score?: number;
  severity?: string;
}

export interface AttackChain {
  status: string;
  narrative?: string;
  stages: AttackChainStage[];
  confidence: number;
  total_events: number;
}

export interface RelatedIncident {
  incident_id: string;
  status: string;
  severity: string;
  primary_threat_type: string;
  source_ip: string | null;
  user_id: string | null;
  aggregate_score: number;
  event_count: number;
  created_at: string | null;
  last_seen: string | null;
  relationship_reason: string;
}

export interface RelatedIncidentListResponse {
  incident_id: string;
  related_incidents: RelatedIncident[];
  count: number;
}

export interface IncidentEvent {
  id: number;
  timestamp: string | null;
  threat_score: number;
  severity: string;
  threat_type: string;
  source_ip: string | null;
  destination_ip: string | null;
  confidence: number;
  explanation: string | null;
  individual_scores: Record<string, number> | null;
}

export interface IncidentEventsResponse {
  incident_id: string;
  events: IncidentEvent[];
}

export interface AttackTechnique {
  technique_id: string;
  technique_name: string;
  tactic: string;
  subtechnique_id?: string | null;
  subtechnique_name?: string | null;
  source_vector: string;
  reason: string;
  confidence: number;
  mapping_version: string;
}

export interface AttackTechniquesData {
  tactics: string[];
  techniques: AttackTechnique[];
}

export interface Incident {
  incident_id: string;
  status: 'OPEN' | 'INVESTIGATING' | 'CONTAINED' | 'RESOLVED' | 'CLOSED' | string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | string;
  primary_threat_type: string;
  source_ip: string | null;
  user_id: string | null;
  assigned_to: string | null;
  event_count: number;
  aggregate_score: number;
  confidence: number;
  first_seen: string | null;
  last_seen: string | null;
  created_at: string | null;
  updated_at: string | null;
  correlation_reason: string | null;
  summary: string | null;
  comprehensive_summary: string | null;
  evidence_hash: string | null;
  attack_chain?: AttackChain | null;
  attack_techniques?: AttackTechniquesData | null;
}

export interface IncidentListResponse {
  incidents: Incident[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface IncidentNote {
  id: number;
  incident_id: string;
  author: string;
  content: string;
  created_at: string;
}

export interface IncidentTimelineEntry {
  type: 'incident_created' | 'threat_event' | 'analyst_note' | 'status_changed' | 'assignment_changed' | string;
  timestamp: string;
  data: Record<string, any>;
}

export interface IncidentTimelineResponse {
  incident_id: string;
  timeline: IncidentTimelineEntry[];
}

export interface IncidentNotesResponse {
  incident_id: string;
  notes: IncidentNote[];
}

// SOAR API Types (Phase 5.3)
export interface PlaybookSummary {
  id: string;
  name: string;
  description: string;
  action_type: string;
  target_type: string;
  target_reference?: string | null;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | string;
  requires_confirmation: boolean;
  supports_dry_run: boolean;
  enabled: boolean;
}

export interface SOARActionRequest {
  playbook_id: string;
  dry_run?: boolean;
  idempotency_key?: string;
  confirmation_token?: string;
}

export interface SOARConfirmationRequest {
  confirmation_token: string;
}

export interface SOARAction {
  action_id: string;
  incident_id: string;
  playbook_id: string;
  action_type: string;
  target_type: string;
  target_reference?: string | null;
  requested_by: string;
  requested_at: string;
  status: 'REQUESTED' | 'CONFIRMED' | 'RUNNING' | 'SUCCEEDED' | 'FAILED' | 'CANCELLED' | 'DRY_RUN' | 'SIMULATED' | 'NOT_CONNECTED' | string;
  dry_run: boolean;
  requires_confirmation: boolean;
  confirmation_token?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  result?: Record<string, any> | null;
  error_message?: string | null;
  idempotency_key?: string | null;
}

