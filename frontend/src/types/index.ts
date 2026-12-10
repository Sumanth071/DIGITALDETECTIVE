export type ContentType = "image" | "video" | "audio" | "text";

export interface User {
  id: string;
  email: string;
  full_name: string;
  organization?: string | null;
  role: string;
  preferred_demo_mode: boolean;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export type VerdictCategory =
  | "Likely Authentic"
  | "Potentially Manipulated"
  | "Likely AI-Generated"
  | "Contextually Misleading"
  | "Inconclusive";

export interface UploadedMedia {
  id: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  width?: number | null;
  height?: number | null;
}

export interface ImageMetadata {
  exif_present: boolean;
  camera_make?: string | null;
  camera_model?: string | null;
  software_used?: string | null;
  captured_at?: string | null;
  gps_latitude?: number | null;
  gps_longitude?: number | null;
  gps_altitude?: number | null;
  inconsistencies: string[];
  raw_exif: Record<string, unknown>;
  forensic_notes?: string | null;
  ela_score?: number | null;
}

export interface ReverseSearchResult {
  id: string;
  provider: string;
  status: string;
  is_demo: boolean;
  match_type: string;
  source_url?: string | null;
  page_title?: string | null;
  domain?: string | null;
  publication_date?: string | null;
  similarity_score?: number | null;
  context_mismatch: boolean;
  context_notes?: string | null;
  thumbnail_url?: string | null;
}

export interface GeolocationResult {
  provider: string;
  status: string;
  is_demo: boolean;
  possible_country?: string | null;
  possible_region?: string | null;
  possible_city?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  coordinates_supported: boolean;
  confidence_level: string;
  confidence_score?: number | null;
  visual_clues: string[];
  alternative_possibilities: string[];
  reasoning?: string | null;
  limitations?: string | null;
}

export interface AIDetectionResult {
  id: string;
  target_type: ContentType;
  provider: string;
  model_name: string;
  status: string;
  is_demo: boolean;
  detection_label: string;
  probability_score?: number | null;
  confidence_level: string;
  signals: string[];
  explanation?: string | null;
  limitations?: string | null;
}

export interface MediaForensicsResult {
  media_kind: "video" | "audio";
  container_format: string;
  duration_seconds?: number | null;
  codec?: string | null;
  sample_rate?: number | null;
  channels?: number | null;
  bitrate_kbps?: number | null;
  frame_rate?: number | null;
  width?: number | null;
  height?: number | null;
  encoder_software?: string | null;
  creation_time?: string | null;
  gps_latitude?: number | null;
  gps_longitude?: number | null;
  acoustic_metrics: Record<string, number | null>;
  visual_temporal_metrics: Record<string, number | null>;
  transcript?: string | null;
  anomalies: string[];
  raw_metadata: Record<string, unknown>;
  forensic_summary?: string | null;
  is_demo: boolean;
}

export interface ContextConsistencyResult {
  overall_status: string;
  consistency_score?: number | null;
  temporal_match: string;
  geographic_match: string;
  scene_match: string;
  source_url_verified: boolean;
  mismatch_reasons: string[];
  supporting_checks: string[];
  plain_english_explanation?: string | null;
}

export interface TextAnalysisResult {
  submitted_text: string;
  article_url?: string | null;
  article_title?: string | null;
  word_count: number;
  language: string;
  contextual_analysis?: string | null;
  contradictions_found: string[];
  verification_limitations: string[];
  status: string;
  is_demo: boolean;
}

export interface ExtractedClaim {
  id: string;
  claim_text: string;
  claim_type: string;
  verification_status: string;
  confidence_level: string;
  supporting_notes?: string | null;
  contradicting_notes?: string | null;
  is_demo: boolean;
}

export interface EvidenceSource {
  id: string;
  claim_id?: string | null;
  title: string;
  url: string;
  domain?: string | null;
  published_date?: string | null;
  stance: string;
  reliability_note?: string | null;
  snippet?: string | null;
  is_demo: boolean;
}

export interface PlainEnglishSummary {
  headline?: string;
  authenticity_answer?: string;
  location_answer?: string;
  evidence_found_summary?: string[];
  reasoning_explanation?: string;
  confidence_explanation?: string;
  user_takeaway?: string;
}

export interface FinalReport {
  id: string;
  investigation_id: string;
  verdict_category: VerdictCategory;
  confidence_level: string;
  evidence_confidence_score?: number | null;
  overall_assessment: string;
  supporting_evidence: string[];
  conflicting_evidence: string[];
  missing_evidence: string[];
  recommended_next_steps: string[];
  limitations: string[];
  plain_english_summary?: PlainEnglishSummary | null;
  synthesis_provider: string;
  is_demo: boolean;
  created_at: string;
}

export interface InvestigationSummary {
  id: string;
  title: string;
  content_type: ContentType;
  status: string;
  current_stage: string;
  progress_percent: number;
  is_demo_data: boolean;
  verdict_category?: VerdictCategory | null;
  confidence_level?: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvestigationDetail {
  id: string;
  title: string;
  content_type: ContentType;
  status: string;
  current_stage: string;
  progress_percent: number;
  stages_status: Record<string, string>;
  source_url?: string | null;
  submitted_context?: string | null;
  is_demo_data: boolean;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
  uploaded_media?: UploadedMedia | null;
  image_metadata?: ImageMetadata | null;
  reverse_search_results: ReverseSearchResult[];
  geolocation_result?: GeolocationResult | null;
  ai_detection_results: AIDetectionResult[];
  text_analysis_result?: TextAnalysisResult | null;
  extracted_claims: ExtractedClaim[];
  evidence_sources: EvidenceSource[];
  media_forensics?: MediaForensicsResult | null;
  context_consistency?: ContextConsistencyResult | null;
  final_report?: FinalReport | null;
}

export interface UnifiedReport {
  report_id: string;
  investigation_id: string;
  title: string;
  content_type: ContentType;
  status: string;
  analysis_timestamp: string;
  source_url?: string | null;
  submitted_context?: string | null;
  is_demo_data: boolean;
  uploaded_media?: UploadedMedia | null;
  image_metadata?: ImageMetadata | null;
  reverse_search_results: ReverseSearchResult[];
  geolocation_result?: GeolocationResult | null;
  ai_detection_results: AIDetectionResult[];
  text_analysis_result?: TextAnalysisResult | null;
  extracted_claims: ExtractedClaim[];
  evidence_sources: EvidenceSource[];
  media_forensics?: MediaForensicsResult | null;
  context_consistency?: ContextConsistencyResult | null;
  final_report: FinalReport;
}

export interface IntegrationInfo {
  configured: boolean;
  label: string;
  mode: string;
}

export interface DashboardStats {
  total_investigations: number;
  images_analyzed: number;
  videos_analyzed: number;
  audio_analyzed: number;
  text_analyses_completed: number;
  potentially_ai_detected: number;
  geolocated_count: number;
  average_confidence_score?: number | null;
  verdict_breakdown: Record<string, number>;
  modality_breakdown: Record<string, number>;
  activity_series: Array<{
    date: string;
    images: number;
    videos: number;
    audio: number;
    text: number;
    total: number;
  }>;
  recent_investigations: InvestigationSummary[];
  integrations: Record<string, IntegrationInfo>;
}
