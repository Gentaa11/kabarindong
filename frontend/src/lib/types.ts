/**
 * Kontrak tipe TypeScript Kabarindong — 100% sinkron dengan `docs/openapi.yaml` (OpenAPI 3.1).
 */

export type SentimentLabel = "positive" | "neutral" | "negative";

export type OrderStatus =
  | "MENUNGGU_PEMBAYARAN"
  | "MENUNGGU_VERIFIKASI"
  | "DISETUJUI"
  | "DITOLAK"
  | "KEDALUWARSA";

export type OrganizationStatus =
  | "PENDING"
  | "APPROVED"
  | "REJECTED"
  | "SUSPENDED";

export type ErrorCode =
  // 17 kode error standar PRD/TRD (selalu credit_charged: false)
  | "INVALID_URL_FORMAT"
  | "UNSUPPORTED_SCHEME"
  | "BLOCKED_DOMAIN"
  | "PRIVATE_ADDRESS"
  | "DNS_FAILED"
  | "SOURCE_NOT_FOUND"
  | "SOURCE_UNREACHABLE"
  | "SOURCE_TIMEOUT"
  | "SOURCE_BLOCKED"
  | "NOT_HTML"
  | "NOT_AN_ARTICLE"
  | "CONTENT_TOO_SHORT"
  | "PAYWALLED"
  | "NOT_INDONESIAN"
  | "JS_REQUIRED"
  | "INSUFFICIENT_CREDIT"
  | "RATE_LIMITED"
  // Kode error autentikasi, otorisasi & sistem
  | "UNAUTHORIZED"
  | "EMAIL_NOT_VERIFIED"
  | "FORBIDDEN"
  | "NOT_FOUND"
  | "CONFLICT"
  | "VALIDATION_ERROR"
  | "INTERNAL_ERROR";

export interface ProblemDetails {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance: string;
  code: ErrorCode;
  credit_charged: boolean;
  request_id: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  database: "connected" | "disconnected";
  model_backend: "dummy" | "svm" | "indobert";
  model_version: string;
  uptime_seconds: number;
}

export interface UrlAnalysisRequest {
  url: string;
}

export interface TextAnalysisRequest {
  title: string;
  content: string;
  portal?: string | null;
  source_url?: string | null;
}

export interface ArticleStats {
  word_count: number;
  sentence_count: number;
  reading_time_minutes: number;
  sentiment_density: number;
}

export interface ArticleMetadata {
  url: string | null;
  portal: string | null;
  title: string;
  published_at: string | null;
  input_type: "url" | "text";
  stats: ArticleStats;
}

export interface SentimentProbabilities {
  positive: number;
  neutral: number;
  negative: number;
}

export interface SentimentSummary {
  label: SentimentLabel;
  confidence: number;
  net_tone: number;
  intensity: number;
  mixed: boolean;
  low_confidence: boolean;
  probabilities: SentimentProbabilities;
}

export interface ClassCounts {
  positive: number;
  neutral: number;
  negative: number;
}

export interface ClassPercentages {
  positive: number;
  neutral: number;
  negative: number;
}

export interface DistributionSummary {
  counts: ClassCounts;
  percentages: ClassPercentages;
}

export interface SentimentFlowPoint {
  index: number;
  is_title: boolean;
  label: SentimentLabel;
  score: number;
}

export interface TermContribution {
  term: string;
  contribution: number;
}

export interface ExplainabilitySummary {
  method: string;
  top_positive_features: TermContribution[];
  top_negative_features: TermContribution[];
}

export interface RepresentativeSentence {
  index: number;
  text_snippet: string;
  margin: number;
}

export interface RepresentativeSentences {
  positive: RepresentativeSentence[];
  negative: RepresentativeSentence[];
}

export interface SentenceResult {
  index: number;
  is_title: boolean;
  text_snippet: string;
  label: SentimentLabel;
  confidence: number;
  score: number;
  top_terms: TermContribution[];
}

export interface WordCountItem {
  word: string;
  count: number;
}

export interface PhraseCountItem {
  phrase: string;
  count: number;
}

export interface WordcloudItem {
  text: string;
  value: number;
}

export interface LexicalAnalysis {
  min_sentences_threshold: number;
  sufficient_sentences: {
    positive: boolean;
    negative: boolean;
  };
  top_words: {
    positive: WordCountItem[];
    negative: WordCountItem[];
  };
  ngrams: {
    bigram: {
      positive: PhraseCountItem[];
      negative: PhraseCountItem[];
    };
    trigram: {
      positive: PhraseCountItem[];
      negative: PhraseCountItem[];
    };
  };
  wordcloud: {
    positive: WordcloudItem[];
    negative: WordcloudItem[];
  };
}

export interface AnalysisResponse {
  id: string;
  schema_version: string;
  model_version: string;
  cached: boolean;
  article: ArticleMetadata;
  sentiment: SentimentSummary;
  distribution: DistributionSummary;
  sentiment_flow: SentimentFlowPoint[];
  explainability: ExplainabilitySummary;
  representative_sentences: RepresentativeSentences;
  sentences: SentenceResult[];
  lexical: LexicalAnalysis;
  processing_time_ms: number;
  created_at: string;
}

export interface AnalysisHistoryItem {
  id: string;
  input_type: "url" | "text";
  portal: string | null;
  title: string;
  label: SentimentLabel;
  confidence: number;
  mixed: boolean;
  low_confidence: boolean;
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export type PaginatedHistoryResponse = PaginatedResponse<AnalysisHistoryItem>;

export interface UsageResponse {
  channel: "web" | "api";
  credit_balance?: number | null;
  credit_reserved?: number | null;
  api_quota_total?: number | null;
  api_quota_used?: number | null;
  api_quota_remaining?: number | null;
  quota_expires_at?: string | null;
  rate_limit_per_minute: number;
}

export interface OrganizationResponse {
  id: string;
  name: string;
  status: OrganizationStatus;
  api_quota_total: number;
  api_quota_used: number;
  quota_expires_at?: string | null;
  rate_limit_per_minute: number;
  rejection_reason?: string | null;
  created_at: string;
}

export interface UserProfileResponse {
  id: string;
  email: string;
  role: "user" | "admin";
  credit_balance: number;
  credit_reserved: number;
  organization: OrganizationResponse | null;
}

export interface PlanItem {
  id: string;
  code: string;
  name: string;
  channel: "web" | "api";
  price_idr: number;
  credits_or_quota: number;
  validity_days?: number | null;
  rate_limit_per_minute: number;
  description?: string | null;
  is_active: boolean;
}

export interface CreateOrderRequest {
  plan_id: string;
  org_id?: string | null;
}

export interface OrderSummary {
  id: string;
  order_code: string;
  plan_name: string;
  status: OrderStatus;
  base_amount_idr: number;
  unique_code: number;
  payable_amount_idr: number;
  expires_at: string;
  created_at: string;
}

export interface OrderDetailResponse extends OrderSummary {
  merchant_name: string;
  qris_image_url: string | null;
  whatsapp_url: string;
  operational_hours: string;
  proof_url: string | null;
  rejection_reason: string | null;
}

export interface PartnerApplicationRequest {
  name: string;
  website?: string | null;
  use_case: string;
  contact_email: string;
  requested_plan_code?: string | null;
}

export interface CreateApiKeyRequest {
  label: string;
  environment: "test" | "live";
}

export interface ApiKeyMetadata {
  id: string;
  label: string;
  environment: "test" | "live";
  key_prefix: string;
  created_at: string;
  revoked_at: string | null;
  last_used_at: string | null;
}

export interface CreateApiKeyResponse extends ApiKeyMetadata {
  raw_key: string;
}

export interface RejectReasonRequest {
  reason: string;
}

export interface ApprovePartnerRequest {
  plan_id: string;
  api_quota_total?: number | null;
  quota_expires_at?: string | null;
}

export type PaginatedAdminOrdersResponse =
  PaginatedResponse<OrderDetailResponse>;

export type PaginatedAdminPartnersResponse =
  PaginatedResponse<OrganizationResponse>;

export interface AuditLogItem {
  id: string;
  actor_user_id: string;
  action: string;
  target_type: string;
  target_id: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export type PaginatedAuditLogsResponse = PaginatedResponse<AuditLogItem>;
