import { ActivityIndicator, Pressable, StyleSheet, Text } from "react-native";

type Props = {
  disabled?: boolean;
  loading?: boolean;
  onPress: () => void;
};

export function BigScanButton({ disabled = false, loading = false, onPress }: Props) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Scan Market"
      disabled={disabled || loading}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        pressed && !disabled ? styles.pressed : null,
        disabled || loading ? styles.disabled : null,
      ]}
    >
      {loading ? <ActivityIndicator color="#ffffff" /> : null}
      <Text style={styles.label}>{loading ? "Scanning..." : "Scan Market"}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    alignItems: "center",
    backgroundColor: "#0f766e",
    borderRadius: 8,
    flexDirection: "row",
    gap: 10,
    justifyContent: "center",
    minHeight: 68,
    paddingHorizontal: 22,
    paddingVertical: 18,
    width: "100%",
  },
  disabled: {
    opacity: 0.68,
  },
  label: {
    color: "#ffffff",
    fontSize: 20,
    fontWeight: "700",
  },
  pressed: {
    transform: [{ scale: 0.99 }],
  },
});
