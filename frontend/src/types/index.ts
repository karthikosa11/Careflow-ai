// Shared TypeScript types for CareFlow AI frontend

export type RequestType =
  | 'HR_INQUIRY'
  | 'CLINICAL_QUESTION'
  | 'INCIDENT_REPORT'
  | 'MEETING_NOTES'
  | 'POLICY_QUESTION';

export type ReviewStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'COMPLETED';

export interface ProcessResult {
  id: number;
  request_type: RequestType;
  confidence: number;
  reasoning: string;
  response: string;
  human_review_required: boolean;
  redacted: boolean;
  time_saved: number;
  metadata: Record<string, unknown>;
  status: ReviewStatus;
}

export interface PendingItem {
  id: number;
  request_type: RequestType;
  input_text: string;
  response: string;
  confidence: number;
  status: ReviewStatus;
  human_review_required: boolean;
  time_saved: number;
  redacted: boolean;
  created_at: string;
}

export interface MetricsByType {
  type: string;
  count: number;
}

export interface DailyTrend {
  date: string;
  requests: number;
}

export interface Metrics {
  total_today: number;
  total_week: number;
  total_all: number;
  time_saved_minutes: number;
  pending_count: number;
  review_rate: number;
  approval_rate: number;
  by_type: MetricsByType[];
  daily_trend: DailyTrend[];
}

export interface ActivityItem {
  id: number;
  request_type: RequestType;
  input_text: string;
  confidence: number;
  status: ReviewStatus;
  human_review_required: boolean;
  time_saved: number;
  redacted: boolean;
  created_at: string;
}

export interface Document {
  id: number;
  filename: string;
  chunk_count: number;
  indexed_at: string;
}

export interface ReviewResponse {
  id: number;
  status: ReviewStatus;
  response: string;
  message: string;
}
