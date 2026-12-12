import { env } from "@/lib/env";

/**
 * Shared frontend API client conventions aligned with Docs/CONVENTIONS.md.
 */
export const API_BASE_URL = env.VITE_API_BASE_URL;

export interface ApiErrorDetail {
  field?: string | null;
  message: string;
}

export interface ApiErrorBody {
  code: string;
  message: string;
  details?: ApiErrorDetail[];
  request_id?: string | null;
}

export interface ApiErrorEnvelope {
  error: ApiErrorBody;
}

export interface PaginationMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: ApiErrorDetail[];
  readonly requestId: string | null;

  constructor(
    status: number,
    code: string,
    message: string,
    options?: { details?: ApiErrorDetail[]; requestId?: string | null },
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = options?.details ?? [];
    this.requestId = options?.requestId ?? null;
  }
}

function isApiErrorEnvelope(payload: unknown): payload is ApiErrorEnvelope {
  if (typeof payload !== "object" || payload === null || !("error" in payload)) {
    return false;
  }
  const err = (payload as { error: unknown }).error;
  return (
    typeof err === "object" &&
    err !== null &&
    typeof (err as { code?: unknown }).code === "string" &&
    typeof (err as { message?: unknown }).message === "string"
  );
}

export interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  workspaceId?: string;
  skipAuthRefresh?: boolean;
}

type AccessTokenGetter = () => string | null;
type SessionRefreshHandler = () => Promise<string | null>;

let accessTokenGetter: AccessTokenGetter | null = null;
let sessionRefreshHandler: SessionRefreshHandler | null = null;

export function setAccessTokenGetter(getter: AccessTokenGetter | null): void {
  accessTokenGetter = getter;
}

export function setSessionRefreshHandler(handler: SessionRefreshHandler | null): void {
  sessionRefreshHandler = handler;
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  const headerRequestId = response.headers.get("X-Request-Id");
  let parsed: unknown = null;
  try {
    parsed = await response.json();
  } catch {
    parsed = null;
  }

  if (isApiErrorEnvelope(parsed)) {
    return new ApiError(response.status, parsed.error.code, parsed.error.message, {
      details: parsed.error.details,
      requestId: parsed.error.request_id ?? headerRequestId,
    });
  }

  return new ApiError(
    response.status,
    `HTTP_${response.status}`,
    `Request failed with status ${response.status}.`,
    { requestId: headerRequestId },
  );
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { body, headers: customHeaders, workspaceId, skipAuthRefresh = false, ...rest } = options;

  const buildHeaders = (overrideToken?: string | null): Headers => {
    const headers = new Headers(customHeaders);
    if (overrideToken) {
      headers.set("Authorization", `Bearer ${overrideToken}`);
    } else if (!headers.has("Authorization") && accessTokenGetter) {
      const token = accessTokenGetter();
      if (token) {
        headers.set("Authorization", `Bearer ${token}`);
      }
    }
    if (workspaceId) {
      headers.set("X-Workspace-Id", workspaceId);
    }
    return headers;
  };

  let serializedBody: BodyInit | undefined;
  let needsJsonHeader = false;
  if (body !== undefined) {
    if (body instanceof FormData || typeof body === "string") {
      serializedBody = body;
    } else {
      needsJsonHeader = true;
      serializedBody = JSON.stringify(body);
    }
  }

  const executeFetch = async (overrideToken?: string | null): Promise<Response> => {
    const headers = buildHeaders(overrideToken);
    if (needsJsonHeader) {
      headers.set("Content-Type", "application/json");
    }
    const normalizedPath = path.startsWith("/") ? path : `/${path}`;
    return fetch(`${API_BASE_URL}${normalizedPath}`, {
      ...rest,
      headers,
      body: serializedBody,
      credentials: "include",
    });
  };

  let response = await executeFetch();

  if (response.status === 401 && !skipAuthRefresh && sessionRefreshHandler) {
    const freshToken = await sessionRefreshHandler();
    if (freshToken) {
      response = await executeFetch(freshToken);
    }
  }

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health", { skipAuthRefresh: true });
}
