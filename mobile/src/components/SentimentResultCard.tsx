import { StyleSheet, Text, View } from "react-native";

import { SourceList } from "@/components/SourceList";
import type { SentimentScanResponse } from "@/types/sentiment";
import { formatDateTime, formatPercent, formatScore, titleCase } from "@/utils/formatting";

type Props = {
  result: SentimentScanResponse;
  backgroundColor: string;
  borderColor: string;
  textColor: string;
  mutedColor: string;
};

export function SentimentResultCard({
  result,
  backgroundColor,
  borderColor,
  textColor,
  mutedColor,
}: Props) {
  const report = result.report;

  return (
    <View style={[styles.card, { backgroundColor, borderColor }]}>
      {result.from_cache ? (
        <Text style={styles.cached}>Using a recent cached scan.</Text>
      ) : null}
      <Text style={[styles.label, { color: mutedColor }]}>Today's sentiment</Text>
      <Text style={[styles.verdict, { color: verdictColor(result.verdict) }]}>
        {result.verdict}
      </Text>
      <View style={styles.metrics}>
        <Metric label="Score" value={formatScore(report.overall_score)} mutedColor={mutedColor} textColor={textColor} />
        <Metric label="Confidence" value={formatPercent(report.confidence)} mutedColor={mutedColor} textColor={textColor} />
        <Metric label="Sources" value={`${report.source_count}`} mutedColor={mutedColor} textColor={textColor} />
      </View>
      <View style={[styles.infoBlock, { borderColor }]}>
        <Text style={[styles.infoText, { color: textColor }]}>
          Signal: {titleCase(report.signal)}
        </Text>
        <Text style={[styles.infoText, { color: textColor }]}>
          Last updated: {formatDateTime(report.generated_at)}
        </Text>
      </View>
      <Text style={[styles.explanation, { color: textColor }]}>{report.explanation}</Text>
      <SourceList
        articles={report.articles}
        borderColor={borderColor}
        textColor={textColor}
        mutedColor={mutedColor}
      />
    </View>
  );
}

type MetricProps = {
  label: string;
  value: string;
  mutedColor: string;
  textColor: string;
};

function Metric({ label, value, mutedColor, textColor }: MetricProps) {
  return (
    <View style={styles.metric}>
      <Text style={[styles.metricLabel, { color: mutedColor }]}>{label}</Text>
      <Text style={[styles.metricValue, { color: textColor }]}>{value}</Text>
    </View>
  );
}

function verdictColor(verdict: string): string {
  if (verdict === "Bullish") {
    return "#0f766e";
  }
  if (verdict === "Bearish") {
    return "#b91c1c";
  }
  if (verdict === "Mixed") {
    return "#a16207";
  }
  if (verdict === "Low Confidence") {
    return "#64748b";
  }
  return "#2563eb";
}

const styles = StyleSheet.create({
  cached: {
    backgroundColor: "#ccfbf1",
    borderRadius: 6,
    color: "#115e59",
    fontSize: 13,
    fontWeight: "700",
    overflow: "hidden",
    paddingHorizontal: 10,
    paddingVertical: 7,
    alignSelf: "flex-start",
  },
  card: {
    borderRadius: 8,
    borderWidth: 1,
    gap: 12,
    padding: 18,
  },
  explanation: {
    fontSize: 15,
    lineHeight: 22,
  },
  infoBlock: {
    borderTopWidth: 1,
    gap: 5,
    paddingTop: 12,
  },
  infoText: {
    fontSize: 14,
    lineHeight: 20,
  },
  label: {
    fontSize: 13,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  metric: {
    flex: 1,
    gap: 4,
    minWidth: 82,
  },
  metricLabel: {
    fontSize: 12,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  metricValue: {
    fontSize: 19,
    fontWeight: "800",
  },
  metrics: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 12,
  },
  verdict: {
    fontSize: 34,
    fontWeight: "800",
  },
});
