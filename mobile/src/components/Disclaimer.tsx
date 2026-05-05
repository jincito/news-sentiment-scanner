import { StyleSheet, Text, View } from "react-native";

type Props = {
  mutedColor: string;
  borderColor: string;
  backgroundColor: string;
};

export function Disclaimer({ mutedColor, borderColor, backgroundColor }: Props) {
  return (
    <View style={[styles.container, { borderColor, backgroundColor }]}>
      <Text style={[styles.text, { color: mutedColor }]}>
        Market context only. For informational purposes only. Not financial advice. Not a
        buy/sell signal. No broker connection or trading execution.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    borderRadius: 8,
    borderWidth: 1,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  text: {
    fontSize: 13,
    lineHeight: 18,
  },
});
