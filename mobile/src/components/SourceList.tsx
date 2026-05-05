import { Linking, Pressable, StyleSheet, Text, View } from "react-native";

import type { SentimentArticle } from "@/types/sentiment";
import { formatDateTime, formatScore, titleCase } from "@/utils/formatting";

type Props = {
  articles: SentimentArticle[];
  borderColor: string;
  textColor: string;
  mutedColor: string;
};

export function SourceList({ articles, borderColor, textColor, mutedColor }: Props) {
  if (articles.length === 0) {
    return null;
  }

  return (
    <View style={styles.container}>
      <Text style={[styles.heading, { color: textColor }]}>Sources</Text>
      {articles.map((article) => (
        <Pressable
          key={`${article.url}-${article.title}`}
          accessibilityRole="link"
          onPress={() => Linking.openURL(article.url)}
          style={[styles.source, { borderColor }]}
        >
          <Text style={[styles.title, { color: textColor }]}>{article.title}</Text>
          <Text style={[styles.meta, { color: mutedColor }]}>
            {article.source} · {formatDateTime(article.published_at)} ·{" "}
            {titleCase(article.sentiment_label)} {formatScore(article.score)}
          </Text>
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 10,
    marginTop: 16,
  },
  heading: {
    fontSize: 16,
    fontWeight: "700",
  },
  meta: {
    fontSize: 12,
    lineHeight: 17,
  },
  source: {
    borderTopWidth: 1,
    gap: 6,
    paddingTop: 12,
  },
  title: {
    fontSize: 15,
    fontWeight: "600",
    lineHeight: 20,
  },
});
