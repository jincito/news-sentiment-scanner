import AsyncStorage from "@react-native-async-storage/async-storage";
import * as Network from "expo-network";
import { StatusBar } from "expo-status-bar";
import { useCallback, useMemo, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  useColorScheme,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { scanMarketSentiment, SentimentApiError } from "@/api/sentimentClient";
import { BigScanButton } from "@/components/BigScanButton";
import { Disclaimer } from "@/components/Disclaimer";
import { MarketChipRow } from "@/components/MarketChipRow";
import { SentimentResultCard } from "@/components/SentimentResultCard";
import type { MarketChoice, SentimentScanResponse } from "@/types/sentiment";

const RECENT_SEARCHES_KEY = "market-sentiment.recent-searches";

const MARKET_CHOICES: MarketChoice[] = [
  {
    label: "Overall Market",
    symbol: null,
    query: "US stock market news sentiment today",
  },
  { label: "Nasdaq / NQ", symbol: "NQ", query: null },
  { label: "S&P / ES", symbol: "ES", query: null },
  { label: "Gold / XAUUSD", symbol: "XAUUSD", query: null },
  { label: "Bitcoin / BTC", symbol: "BTC", query: null },
  { label: "Trump / Tariffs", symbol: "TRUMP", query: null },
];

export function HomeScreen() {
  const scheme = useColorScheme();
  const palette = useMemo(() => colorsForScheme(scheme), [scheme]);
  const [selectedMarket, setSelectedMarket] = useState<MarketChoice>(MARKET_CHOICES[0]);
  const [result, setResult] = useState<SentimentScanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleScan = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const networkState = await Network.getNetworkStateAsync();
      if (networkState.isInternetReachable === false || networkState.isConnected === false) {
        throw new SentimentApiError(
          "offline",
          "You appear to be offline. Check your connection and try again.",
        );
      }

      const response = await scanMarketSentiment({
        symbol: selectedMarket.symbol,
        query: selectedMarket.query,
        detail: true,
      });
      setResult(response);
      await saveRecentSearch(selectedMarket);
    } catch (scanError) {
      if (scanError instanceof SentimentApiError) {
        setError(scanError.message);
      } else {
        setError("Market scan is unavailable. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }, [selectedMarket]);

  return (
    <SafeAreaView style={[styles.safeArea, { backgroundColor: palette.background }]}>
      <StatusBar style={scheme === "dark" ? "light" : "dark"} />
      <KeyboardAvoidingView
        behavior={Platform.OS === "ios" ? "padding" : undefined}
        style={styles.keyboardAvoiding}
      >
        <ScrollView
          contentInsetAdjustmentBehavior="automatic"
          contentContainerStyle={styles.content}
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.header}>
            <Text style={[styles.title, { color: palette.text }]}>Market Sentiment</Text>
            <Text style={[styles.subtitle, { color: palette.muted }]}>
              Scan today's market news sentiment.
            </Text>
          </View>

          <View style={styles.primaryAction}>
            <BigScanButton loading={loading} onPress={handleScan} />
            <MarketChipRow
              choices={MARKET_CHOICES}
              selected={selectedMarket}
              onSelect={setSelectedMarket}
              borderColor={palette.border}
              textColor={palette.text}
              mutedColor={palette.muted}
            />
          </View>

          {error ? (
            <View
              accessibilityRole="alert"
              style={[
                styles.errorBox,
                { backgroundColor: palette.errorBackground, borderColor: palette.errorBorder },
              ]}
            >
              <Text style={[styles.errorText, { color: palette.errorText }]}>{error}</Text>
            </View>
          ) : null}

          {result ? (
            <SentimentResultCard
              result={result}
              backgroundColor={palette.card}
              borderColor={palette.border}
              textColor={palette.text}
              mutedColor={palette.muted}
            />
          ) : null}

          <Disclaimer
            mutedColor={palette.muted}
            borderColor={palette.border}
            backgroundColor={palette.disclaimer}
          />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

async function saveRecentSearch(choice: MarketChoice): Promise<void> {
  const raw = await AsyncStorage.getItem(RECENT_SEARCHES_KEY);
  const existing = raw ? (JSON.parse(raw) as MarketChoice[]) : [];
  const updated = [choice, ...existing.filter((item) => item.label !== choice.label)].slice(0, 5);
  await AsyncStorage.setItem(RECENT_SEARCHES_KEY, JSON.stringify(updated));
}

function colorsForScheme(scheme: string | null | undefined) {
  if (scheme === "dark") {
    return {
      background: "#020617",
      border: "#1e293b",
      card: "#0f172a",
      disclaimer: "#0b1220",
      errorBackground: "#2a1114",
      errorBorder: "#7f1d1d",
      errorText: "#fecaca",
      muted: "#94a3b8",
      text: "#f8fafc",
    };
  }
  return {
    background: "#f8fafc",
    border: "#d8dee8",
    card: "#ffffff",
    disclaimer: "#f1f5f9",
    errorBackground: "#fff1f2",
    errorBorder: "#fecdd3",
    errorText: "#9f1239",
    muted: "#64748b",
    text: "#0f172a",
  };
}

const styles = StyleSheet.create({
  content: {
    gap: 22,
    paddingBottom: 28,
    paddingHorizontal: 22,
    paddingTop: 18,
  },
  errorBox: {
    borderRadius: 8,
    borderWidth: 1,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  errorText: {
    fontSize: 15,
    lineHeight: 21,
  },
  header: {
    gap: 8,
    paddingTop: 10,
  },
  keyboardAvoiding: {
    flex: 1,
  },
  primaryAction: {
    gap: 14,
  },
  safeArea: {
    flex: 1,
  },
  subtitle: {
    fontSize: 17,
    lineHeight: 23,
  },
  title: {
    fontSize: 34,
    fontWeight: "800",
  },
});
