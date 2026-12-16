import { getSupabaseClient, isSupabaseConfigured } from "./supabase";
import type {
  AnalysisResponse,
  ApiKeyMetadata,
  ApprovePartnerRequest,
  CreateApiKeyRequest,
  CreateApiKeyResponse,
  CreateOrderRequest,
  ErrorCode,
  HealthResponse,
  OrderDetailResponse,
  OrderStatus,
  OrderSummary,
  OrganizationResponse,
  OrganizationStatus,
  PaginatedAdminOrdersResponse,
  PaginatedAdminPartnersResponse,
  PaginatedAuditLogsResponse,
  PaginatedHistoryResponse,
  PartnerApplicationRequest,
  PlanItem,
  ProblemDetails,
  RejectReasonRequest,
  SentimentLabel,
  TextAnalysisRequest,
  UrlAnalysisRequest,
  UsageResponse,
  UserProfileResponse,
} from "./types";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:7860";

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  return (configured || DEFAULT_API_BASE_URL).replace(/\/+$/, "");
}

/**
 * Error terstruktur yang memetakan respons RFC 7807 (`application/problem+json`)
 * dari Backend FastAPI Kabarindong.
 */
export class ApiProblemError extends Error {
  readonly status: number;
  readonly code: ErrorCode;
  readonly title: string;
  readonly detail: string;
  readonly instance: string;
  readonly creditCharged: boolean;
  readonly requestId: string;
  readonly retryAfter?: number;

  constructor(problem: ProblemDetails, retryAfter?: number) {
    super(problem.detail || problem.title);
    this.name = "ApiProblemError";
    this.status = problem.status;
    this.code = problem.code;
    this.title = problem.title;
    this.detail = problem.detail;
    this.instance = problem.instance;
    this.creditCharged = problem.credit_charged;
    this.requestId = problem.request_id;
    this.retryAfter = retryAfter;
  }
}

export interface ApiRequestOptions {
  method?: "GET" | "POST" | "DELETE";
  body?: unknown;
  formData?: FormData;
  /** Default `true` — menyisipkan `Authorization: Bearer <access_token>` bila sesi ada. */
  auth?: boolean;
  /** Timeout permintaan dalam milidetik (default 30.000 ms). */
  timeoutMs?: number;
  signal?: AbortSignal;
}

async function getAccessToken(): Promise<string | null> {
  if (!isSupabaseConfigured()) {
    return null;
  }
  const { data } = await getSupabaseClient().auth.getSession();
  return data.session?.access_token ?? null;
}

function parseProblemFallback(
  status: number,
  path: string,
  payload: unknown,
  requestIdHeader: string | null
): ProblemDetails {
  if (
    payload &&
    typeof payload === "object" &&
    "code" in payload &&
    "detail" in payload &&
    "title" in payload
  ) {
    const raw = payload as Partial<ProblemDetails>;
    return {
      type: raw.type ?? "https://kabarindong.docs/errors/internal-error",
      title: raw.title ?? "Terjadi kesalahan",
      status: raw.status ?? status,
      detail: raw.detail ?? "Permintaan tidak dapat diproses.",
      instance: raw.instance ?? path,
      code: (raw.code ?? "INTERNAL_ERROR") as ErrorCode,
      credit_charged: raw.credit_charged ?? false,
      request_id: raw.request_id ?? requestIdHeader ?? "unknown",
    };
  }

  return {
    type: "https://kabarindong.docs/errors/internal-error",
    title: "Kesalahan layanan",
    status,
    detail: "Server mengembalikan respons error yang tidak dikenali.",
    instance: path,
    code: status === 401 ? "UNAUTHORIZED" : "INTERNAL_ERROR",
    credit_charged: false,
    request_id: requestIdHeader ?? "unknown",
  };
}

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {}
): Promise<T> {
  const {
    method = "GET",
    body,
    formData,
    auth = true,
    timeoutMs = 30_000,
    signal,
  } = options;

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = `${getApiBaseUrl()}${normalizedPath}`;

  const headers = new Headers();
  headers.set("Accept", "application/json, application/problem+json");

  if (body !== undefined && !formData) {
    headers.set("Content-Type", "application/json");
  }

  if (auth) {
    const token = await getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  const controller = new AbortController();
  const timeoutHandle = setTimeout(() => controller.abort(), timeoutMs);

  const onExternalAbort = () => controller.abort();
  if (signal) {
    if (signal.aborted) {
      controller.abort();
    } else {
      signal.addEventListener("abort", onExternalAbort, { once: true });
    }
  }

  try {
    const response = await fetch(url, {
      method,
      headers,
      body: formData ?? (body !== undefined ? JSON.stringify(body) : undefined),
      signal: controller.signal,
    });

    const requestIdHeader = response.headers.get("X-Request-Id");
    const retryAfterHeader = response.headers.get("Retry-After");
    const retryAfter = retryAfterHeader
      ? Number.parseInt(retryAfterHeader, 10)
      : undefined;

    const text = await response.text();
    let parsed: unknown = null;
    if (text) {
      try {
        parsed = JSON.parse(text);
      } catch {
        parsed = null;
      }
    }

    if (!response.ok) {
      const problem = parseProblemFallback(
        response.status,
        normalizedPath,
        parsed,
        requestIdHeader
      );
      throw new ApiProblemError(
        problem,
        Number.isFinite(retryAfter) ? retryAfter : undefined
      );
    }

    return parsed as T;
  } catch (err) {
    if (err instanceof ApiProblemError) {
      throw err;
    }

    const isAbort = err instanceof Error && err.name === "AbortError";
    throw new ApiProblemError({
      type: isAbort
        ? "https://kabarindong.docs/errors/source-timeout"
        : "https://kabarindong.docs/errors/source-unreachable",
      title: isAbort
        ? "Waktu tunggu server habis"
        : "Tidak dapat terhubung ke server API",
      status: isAbort ? 504 : 503,
      detail: isAbort
        ? "Permintaan melebihi batas waktu. Server mungkin sedang bangun dari mode hemat daya."
        : "Gagal menghubungi server API Kabarindong. Periksa koneksi internet Anda lalu coba lagi.",
      instance: normalizedPath,
      code: isAbort ? "SOURCE_TIMEOUT" : "SOURCE_UNREACHABLE",
      credit_charged: false,
      request_id: "client_network",
    });
  } finally {
    clearTimeout(timeoutHandle);
    if (signal) {
      signal.removeEventListener("abort", onExternalAbort);
    }
  }
}

/* ---------- Endpoint Helper Functions (OpenAPI 3.1) ---------- */

export function getHealth(options?: {
  timeoutMs?: number;
  signal?: AbortSignal;
}): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/v1/health", {
    method: "GET",
    auth: false,
    timeoutMs: options?.timeoutMs ?? 60_000,
    signal: options?.signal,
  });
}

export function getCurrentUser(): Promise<UserProfileResponse> {
  return apiRequest<UserProfileResponse>("/me", { method: "GET", auth: true });
}

export function getUsage(): Promise<UsageResponse> {
  return apiRequest<UsageResponse>("/v1/usage", { method: "GET", auth: true });
}

export function listPlans(channel?: "web" | "api"): Promise<{ items: PlanItem[] }> {
  const query = channel ? `?channel=${encodeURIComponent(channel)}` : "";
  return apiRequest<{ items: PlanItem[] }>(`/plans${query}`, {
    method: "GET",
    auth: false,
  });
}

export function createUrlAnalysis(
  payload: UrlAnalysisRequest
): Promise<AnalysisResponse> {
  return apiRequest<AnalysisResponse>("/v1/analyses", {
    method: "POST",
    body: payload,
    auth: true,
    timeoutMs: 45_000,
  });
}

export function createTextAnalysis(
  payload: TextAnalysisRequest
): Promise<AnalysisResponse> {
  return apiRequest<AnalysisResponse>("/v1/analyses/text", {
    method: "POST",
    body: payload,
    auth: true,
    timeoutMs: 30_000,
  });
}

export function listAnalyses(params?: {
  page?: number;
  page_size?: number;
  label?: SentimentLabel;
  q?: string;
}): Promise<PaginatedHistoryResponse> {
  const search = new URLSearchParams();
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  if (params?.label) search.set("label", params.label);
  if (params?.q) search.set("q", params.q);
  const qs = search.toString();
  return apiRequest<PaginatedHistoryResponse>(
    `/v1/analyses${qs ? `?${qs}` : ""}`,
    { method: "GET", auth: true }
  );
}

export function getAnalysisDetail(id: string): Promise<AnalysisResponse> {
  return apiRequest<AnalysisResponse>(
    `/v1/analyses/${encodeURIComponent(id)}`,
    { method: "GET", auth: true }
  );
}

export function createOrder(
  payload: CreateOrderRequest
): Promise<OrderDetailResponse> {
  return apiRequest<OrderDetailResponse>("/orders", {
    method: "POST",
    body: payload,
    auth: true,
  });
}

export function listUserOrders(): Promise<{ items: OrderSummary[] }> {
  return apiRequest<{ items: OrderSummary[] }>("/orders", {
    method: "GET",
    auth: true,
  });
}

export function getOrderDetail(orderId: string): Promise<OrderDetailResponse> {
  return apiRequest<OrderDetailResponse>(
    `/orders/${encodeURIComponent(orderId)}`,
    { method: "GET", auth: true }
  );
}

export function confirmOrderPayment(
  orderId: string,
  payload: { proof?: File | null; notes?: string }
): Promise<OrderDetailResponse> {
  const formData = new FormData();
  if (payload.proof) {
    formData.append("proof", payload.proof);
  }
  if (payload.notes) {
    formData.append("notes", payload.notes);
  }
  return apiRequest<OrderDetailResponse>(
    `/orders/${encodeURIComponent(orderId)}/confirm-payment`,
    {
      method: "POST",
      formData,
      auth: true,
    }
  );
}

/* ---------- Partner API Helpers ---------- */

export function submitPartnerApplication(
  payload: PartnerApplicationRequest
): Promise<OrganizationResponse> {
  return apiRequest<OrganizationResponse>("/partner/applications", {
    method: "POST",
    body: payload,
    auth: true,
  });
}

export function getMyPartnerApplication(): Promise<OrganizationResponse> {
  return apiRequest<OrganizationResponse>("/partner/applications/me", {
    method: "GET",
    auth: true,
  });
}

export function createPartnerApiKey(
  payload: CreateApiKeyRequest
): Promise<CreateApiKeyResponse> {
  return apiRequest<CreateApiKeyResponse>("/partner/keys", {
    method: "POST",
    body: payload,
    auth: true,
  });
}

export function listPartnerApiKeys(): Promise<{ items: ApiKeyMetadata[] }> {
  return apiRequest<{ items: ApiKeyMetadata[] }>("/partner/keys", {
    method: "GET",
    auth: true,
  });
}

export function revokePartnerApiKey(keyId: string): Promise<ApiKeyMetadata> {
  return apiRequest<ApiKeyMetadata>(
    `/partner/keys/${encodeURIComponent(keyId)}`,
    {
      method: "DELETE",
      auth: true,
    }
  );
}

/* ---------- Admin Helpers ---------- */

export function listAdminOrders(params?: {
  status?: OrderStatus;
  page?: number;
  page_size?: number;
}): Promise<PaginatedAdminOrdersResponse> {
  const search = new URLSearchParams();
  if (params?.status) search.set("status", params.status);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiRequest<PaginatedAdminOrdersResponse>(
    `/admin/orders${qs ? `?${qs}` : ""}`,
    { method: "GET", auth: true }
  );
}

export function approveAdminOrder(orderId: string): Promise<OrderDetailResponse> {
  return apiRequest<OrderDetailResponse>(
    `/admin/orders/${encodeURIComponent(orderId)}/approve`,
    { method: "POST", auth: true }
  );
}

export function rejectAdminOrder(
  orderId: string,
  payload: RejectReasonRequest
): Promise<OrderDetailResponse> {
  return apiRequest<OrderDetailResponse>(
    `/admin/orders/${encodeURIComponent(orderId)}/reject`,
    { method: "POST", body: payload, auth: true }
  );
}

export function listAdminPartners(params?: {
  status?: OrganizationStatus;
  page?: number;
  page_size?: number;
}): Promise<PaginatedAdminPartnersResponse> {
  const search = new URLSearchParams();
  if (params?.status) search.set("status", params.status);
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiRequest<PaginatedAdminPartnersResponse>(
    `/admin/partners${qs ? `?${qs}` : ""}`,
    { method: "GET", auth: true }
  );
}

export function approveAdminPartner(
  orgId: string,
  payload: ApprovePartnerRequest
): Promise<OrganizationResponse> {
  return apiRequest<OrganizationResponse>(
    `/admin/partners/${encodeURIComponent(orgId)}/approve`,
    { method: "POST", body: payload, auth: true }
  );
}

export function rejectAdminPartner(
  orgId: string,
  payload: RejectReasonRequest
): Promise<OrganizationResponse> {
  return apiRequest<OrganizationResponse>(
    `/admin/partners/${encodeURIComponent(orgId)}/reject`,
    { method: "POST", body: payload, auth: true }
  );
}

export function listAdminAuditLogs(params?: {
  page?: number;
  page_size?: number;
}): Promise<PaginatedAuditLogsResponse> {
  const search = new URLSearchParams();
  if (params?.page) search.set("page", String(params.page));
  if (params?.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiRequest<PaginatedAuditLogsResponse>(
    `/admin/audit-logs${qs ? `?${qs}` : ""}`,
    { method: "GET", auth: true }
  );
}
