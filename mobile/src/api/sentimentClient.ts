import type { SentimentScanRequest, SentimentScanResponse } from "@/types/sentiment";

const DEFAULT_TIMEOUT_MS = 18000;
const APP_CLIENT = "ios";
const APP_VERSION = "0.1.0";

export class SentimentApiError extends Error {
  code: "timeout" | "offline" | "config" | "api" | "network";

  constructor(code: SentimentApiError["code"], message: string) {
    super(message);
    this.name = "SentimentApiError";
    this.code = code;
  }
}

export async function scanMarketSentiment(
  request: SentimentScanRequest,
  timeoutMs = DEFAULT_TIMEOUT_MS,
): Promise<SentimentScanResponse> {
  const baseUrl = process.env.EXPO_PUBLIC_API_BASE_URL;
  if (!baseUrl) {
    throw new SentimentApiError("config", "Backend URL is not configured.");
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      "X-App-Client": APP_CLIENT,
      "X-App-Version": APP_VERSION,
    };
    const publicAppKey = process.env.EXPO_PUBLIC_APP_KEY;
    if (publicAppKey) {
      headers["X-App-Key"] = publicAppKey;
    }

    const response = await fetch(`${baseUrl.replace(/\/$/, "")}/v1/sentiment/scan`, {
      method: "POST",
      headers,
      body: JSON.stringify(request),
      signal: controller.signal,
    });

    const payload = (await response.json().catch(() => null)) as
      | SentimentScanResponse
      | { error?: { message?: string } }
      | null;

    if (!response.ok) {
      const message =
        payload && "error" in payload && payload.error?.message
          ? payload.error.message
          : "Market scan is temporarily unavailable. Please try again.";
      throw new SentimentApiError("api", message);
    }

    return payload as SentimentScanResponse;
  } catch (error) {
    if (error instanceof SentimentApiError) {
      throw error;
    }
    if (error instanceof Error && error.name === "AbortError") {
      throw new SentimentApiError("timeout", "Market scan took too long. Please try again.");
    }
    throw new SentimentApiError("network", "Market scan is unavailable. Please try again.");
  } finally {
    clearTimeout(timeoutId);
  }
}
