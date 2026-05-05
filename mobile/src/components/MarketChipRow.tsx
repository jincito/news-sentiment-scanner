import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import type { MarketChoice } from "@/types/sentiment";

type Props = {
  choices: MarketChoice[];
  selected: MarketChoice;
  onSelect: (choice: MarketChoice) => void;
  borderColor: string;
  textColor: string;
  mutedColor: string;
};

export function MarketChipRow({
  choices,
  selected,
  onSelect,
  borderColor,
  textColor,
  mutedColor,
}: Props) {
  return (
    <View style={styles.wrapper}>
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.content}
      >
        {choices.map((choice) => {
          const active = selected.label === choice.label;
          return (
            <Pressable
              key={choice.label}
              accessibilityRole="button"
              accessibilityState={{ selected: active }}
              onPress={() => onSelect(choice)}
              style={[
                styles.chip,
                { borderColor },
                active ? styles.activeChip : null,
              ]}
            >
              <Text style={[styles.chipText, { color: active ? "#ffffff" : textColor }]}>
                {choice.label}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>
      <Text style={[styles.helper, { color: mutedColor }]}>Optional market focus</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  activeChip: {
    backgroundColor: "#0f766e",
    borderColor: "#0f766e",
  },
  chip: {
    borderRadius: 8,
    borderWidth: 1,
    paddingHorizontal: 12,
    paddingVertical: 9,
  },
  chipText: {
    fontSize: 14,
    fontWeight: "600",
  },
  content: {
    gap: 8,
    paddingRight: 4,
  },
  helper: {
    fontSize: 12,
    marginTop: 8,
  },
  wrapper: {
    gap: 0,
  },
});
