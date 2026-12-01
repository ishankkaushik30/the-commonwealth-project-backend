/**
 * The Wealth Project — Centralized Typed API Client & Latency Tracker
 * Parent Legal Entity: J Qube Innovations Private Limited
 */

import {
  ApiLogEntry,
  MadDebtTrapRequest,
  MadDebtTrapResponse,
  OnboardingGateResponse,
  ManualCreditScoreRequest,
  SoftPullInitiateRequest,
  SoftPullInitiateResponse,
  SoftPullVerifyRequest,
  SoftPullVerifyResponse,
  CardCatalogItem,
  UserHoldingsPayload,
  AnalyzePortfolioRequest,
  AnalyzePortfolioResponse,
  SessionMode,
  SupportedLocale,
} from './types';

// Read API base URL from Vite environment variables (fallback: http://127.0.0.1:8000)
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

type LogListener = (logs: ApiLogEntry[]) => void;

class ApiClient {
  private mode: SessionMode = 'guest';
  private authToken: string | null = null;
  private guestSessionId: string;
  private locale: SupportedLocale = 'en';
  private logs: ApiLogEntry[] = [];
  private listeners: Set<LogListener> = new Set();

  constructor() {
    // Generate or retrieve persistent guest UUID for the browser tab
    let savedGuestId = localStorage.getItem('twp_guest_session_id');
    if (!savedGuestId) {
      savedGuestId = 'guest_' + crypto.randomUUID();
      localStorage.setItem('twp_guest_session_id', savedGuestId);
    }
    this.guestSessionId = savedGuestId;

    // Restore saved auth token if present
    const savedToken = localStorage.getItem('twp_auth_token');
    if (savedToken) {
      this.authToken = savedToken;
      this.mode = 'authenticated';
    }
  }

  // Session & Locale Controls
  public setSessionMode(mode: SessionMode) {
    this.mode = mode;
  }

  public getSessionMode(): SessionMode {
    return this.mode;
  }

  public setAuthToken(token: string | null) {
    this.authToken = token;
    if (token) {
      localStorage.setItem('twp_auth_token', token);
      this.mode = 'authenticated';
    } else {
      localStorage.removeItem('twp_auth_token');
      this.mode = 'guest';
    }
  }

  public getAuthToken(): string | null {
    return this.authToken;
  }

  public getGuestSessionId(): string {
    return this.guestSessionId;
  }

  public resetGuestSession() {
    this.guestSessionId = 'guest_' + crypto.randomUUID();
    localStorage.setItem('twp_guest_session_id', this.guestSessionId);
  }

  public setLocale(locale: SupportedLocale) {
    this.locale = locale;
  }

  public getLocale(): SupportedLocale {
    return this.locale;
  }

  // Inspector Subscriptions
  public subscribeLogs(listener: LogListener) {
    this.listeners.add(listener);
    listener([...this.logs]);
    return () => this.listeners.delete(listener);
  }

  public clearLogs() {
    this.logs = [];
    this.notifyListeners();
  }

  private notifyListeners() {
    for (const listener of this.listeners) {
      listener([...this.logs]);
    }
  }

  // Core HTTP Dispatcher with Round-trip Latency Measurement
  private async request<T>(
    endpoint: string,
    options: RequestInit = {},
    customHeaders: Record<string, string> = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;
    const headers: Record<string, string> = {
      'Accept-Language': this.locale === 'hi' ? 'hi' : 'en',
      ...customHeaders,
    };

    // Support Clean Session Modes
    if (this.mode === 'authenticated' && this.authToken) {
      headers['Authorization'] = `Bearer ${this.authToken}`;
    } else {
      // Ephemeral Guest Mode (Zero DB Writes)
      const cleanGuestId = this.guestSessionId.startsWith('guest_')
        ? this.guestSessionId.slice(6)
        : this.guestSessionId;
      headers['X-Guest-Session-Id'] = cleanGuestId;
    }

    if (!(options.body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
    }

    const startTime = performance.now();
    let status = 0;
    let responseBody: any = null;
    const responseHeaders: Record<string, string> = {};

    try {
      const response = await fetch(url, {
        ...options,
        headers,
      });

      status = response.status;
      response.headers.forEach((val, key) => {
        responseHeaders[key] = val;
      });

      const contentType = response.headers.get('content-type') || '';
      if (contentType.includes('application/json')) {
        responseBody = await response.json();
      } else {
        responseBody = await response.text();
      }

      if (!response.ok) {
        throw new Error(
          (responseBody && responseBody.detail) ||
          (typeof responseBody === 'string' ? responseBody : `HTTP ${response.status}`)
        );
      }

      return responseBody as T;
    } catch (err: any) {
      if (!responseBody) {
        responseBody = { error: err.message };
      }
      if (err.message === 'Failed to fetch' || err.name === 'TypeError') {
        const helpfulError = new Error(
          `Failed to fetch: Cannot connect to backend server at ${API_BASE_URL}. Ensure the backend is running in a terminal with 'python src/gateway.py'.`
        );
        throw helpfulError;
      }
      throw err;
    } finally {
      const durationMs = Math.round(performance.now() - startTime);
      const logEntry: ApiLogEntry = {
        id: crypto.randomUUID(),
        timestamp: new Date().toLocaleTimeString(),
        method: options.method || 'GET',
        url,
        status,
        durationMs,
        isSlaExceeded: durationMs > 2500, // SLA: 2,500ms
        requestHeaders: headers,
        requestBody: options.body instanceof FormData ? '[Multipart FormData File]' : (options.body ? JSON.parse(options.body as string) : undefined),
        responseHeaders,
        responseBody,
      };

      this.logs.unshift(logEntry);
      if (this.logs.length > 50) this.logs.pop();
      this.notifyListeners();
    }
  }

  // ---------------------------------------------------------------------------
  // API Endpoints
  // ---------------------------------------------------------------------------

  public async getHealth(): Promise<{ status: string; entity: string; sovereignty_region: string; tls_enforced: string }> {
    return this.request('/api/v1/health', { method: 'GET' });
  }

  public async createDevToken(userId?: string, email?: string, role: string = 'user'): Promise<{ access_token: string }> {
    return this.request('/api/v1/auth/token', {
      method: 'POST',
      body: JSON.stringify({
        user_id: userId || 'a0000000-0000-0000-0000-000000000001',
        email: email || 'user@thewealthproject.in',
        role,
      }),
    });
  }

  public async getOnboardingGate(tier?: string): Promise<OnboardingGateResponse> {
    const query = tier ? `?tier=${encodeURIComponent(tier)}` : '';
    return this.request(`/api/v1/credit-cards/onboarding-gate${query}`, { method: 'GET' });
  }

  public async recordSanityPledge(ack: boolean, pledgeVersion: string = 'TWP_30_50_V1'): Promise<any> {
    const payload = { acknowledged: ack, pledge_version: pledgeVersion };
    return this.request('/api/v1/credit-cards/sanity-pledge', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public async resetSanityPledge(): Promise<any> {
    return this.request('/api/v1/credit-cards/sanity-pledge/reset', {
      method: 'POST',
    });
  }

  public async calculateMadTrap(params: MadDebtTrapRequest): Promise<MadDebtTrapResponse> {
    return this.request('/api/v1/credit-cards/calculators/mad-trap', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  public async evaluateUtilization(params: {
    cards: { card_id: string; credit_limit: number; current_outstanding: number }[];
    monthly_spend_inr?: number;
    billing_cycle_day?: number;
  }): Promise<any> {
    return this.request('/api/v1/engines/utilization', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  public async evaluateCardClosure(params: {
    card_id: string;
    cards: { card_id: string; credit_limit: number; current_outstanding: number }[];
    oldest_card_id?: string;
  }): Promise<any> {
    return this.request('/api/v1/engines/card-closure-check', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  public async recordManualCreditScore(params: ManualCreditScoreRequest): Promise<any> {
    return this.request('/api/v1/profile/credit-score/manual', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  public async initiateSoftPull(params: SoftPullInitiateRequest): Promise<SoftPullInitiateResponse> {
    return this.request('/api/v1/profile/credit-score/soft-pull/initiate', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  public async verifySoftPullOtp(params: SoftPullVerifyRequest): Promise<SoftPullVerifyResponse> {
    return this.request('/api/v1/profile/credit-score/soft-pull/verify', {
      method: 'POST',
      body: JSON.stringify(params),
    });
  }

  public async uploadCibilPdf(file: File, pdfPassword?: string, dpdpConsent: boolean = true): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    if (pdfPassword) formData.append('pdf_password', pdfPassword);
    formData.append('dpdp_consent_accepted', String(dpdpConsent));

    return this.request('/api/v1/profile/credit-score/cibil-pdf', {
      method: 'POST',
      body: formData,
    });
  }

  public async searchCatalog(query?: string, tier?: string): Promise<CardCatalogItem[]> {
    const params = new URLSearchParams();
    if (query) params.append('q', query);
    if (tier) params.append('tier', tier);
    const qs = params.toString() ? `?${params.toString()}` : '';
    const res: any = await this.request(`/api/v1/credit-cards/catalog/search${qs}`, { method: 'GET' });

    // Safe Array Normalization: handle direct array, wrappers (.cards, .items, .results, .data), or fallback to []
    if (Array.isArray(res)) return res;
    if (Array.isArray(res?.cards)) return res.cards;
    if (Array.isArray(res?.items)) return res.items;
    if (Array.isArray(res?.results)) return res.results;
    if (Array.isArray(res?.data?.cards)) return res.data.cards;
    if (Array.isArray(res?.data)) return res.data;
    return [];
  }

  public async submitHoldings(payload: UserHoldingsPayload): Promise<any> {
    return this.request('/api/v1/credit-cards/holdings', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  public async analyzePortfolio(payload: AnalyzePortfolioRequest): Promise<AnalyzePortfolioResponse> {
    return this.request('/api/v1/credit-cards/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }
}

// Export singleton instance
export const apiClient = new ApiClient();
