export type MarketChoice = {
  label: string;
  symbol: string | null;
  query: string | null;
};

export type SentimentScanRequest = {
  symbol: string | null;
  query: string | null;
  detail: boolean;
};

export type SentimentArticle = {
  title: string;
  source: string;
  url: string;
  published_at: string;
  sentiment_label: string;
  score: number;
};

export type MarketSentimentReport = {
  symbol: string | null;
  query: string;
  overall_score: number;
  overall_label: string;
  confidence: number;
  source_count: number;
  signal: string;
  dispersion: number;
  model_name: string;
  explanation: string;
  articles: SentimentArticle[];
  generated_at: string;
};

export type SentimentScanResponse = {
  report: MarketSentimentReport;
  verdict: "Bullish" | "Bearish" | "Neutral" | "Low Confidence" | "Mixed" | string;
  from_cache: boolean;
};
