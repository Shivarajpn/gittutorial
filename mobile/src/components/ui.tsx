import type { ReactNode } from 'react';
import {
  ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, type TextInputProps,
  type TextProps, View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTheme } from '@/hooks/use-theme';
import { strings } from '@/i18n';

export function Screen({ children }: { children: ReactNode }) {
  const theme = useTheme();
  const insets = useSafeAreaInsets();
  return (
    <ScrollView
      style={{ backgroundColor: theme.background }}
      contentContainerStyle={[styles.screen, { paddingBottom: insets.bottom + 24 }]}
      keyboardShouldPersistTaps="handled">
      {children}
    </ScrollView>
  );
}

type Tone = 'text' | 'muted' | 'danger' | 'warning' | 'primary';

interface LabelProps extends TextProps {
  variant?: 'title' | 'heading' | 'body' | 'small';
  tone?: Tone;
}

export function Label({ variant = 'body', tone = 'text', style, ...props }: LabelProps) {
  const theme = useTheme();
  return <Text {...props} style={[styles[variant], { color: theme[tone] }, style]} />;
}

export function Card({ children }: { children: ReactNode }) {
  const theme = useTheme();
  return (
    <View style={[styles.card, { backgroundColor: theme.card, borderColor: theme.border }]}>
      {children}
    </View>
  );
}

interface ButtonProps {
  title: string;
  onPress: () => void;
  kind?: 'primary' | 'secondary' | 'danger';
  busy?: boolean;
  disabled?: boolean;
}

export function Button({ title, onPress, kind = 'primary', busy, disabled }: ButtonProps) {
  const theme = useTheme();
  const color = { primary: theme.onPrimary, secondary: theme.primary, danger: theme.danger }[kind];
  const off = Boolean(busy || disabled);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ disabled: off, busy: Boolean(busy) }}
      disabled={off}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: kind === 'primary' ? theme.primary : 'transparent' },
        { borderColor: kind === 'danger' ? theme.danger : theme.primary },
        { opacity: off ? 0.5 : pressed ? 0.8 : 1 },
      ]}>
      {busy ? <ActivityIndicator color={color} /> : <Text style={[styles.buttonText, { color }]}>{title}</Text>}
    </Pressable>
  );
}

export function Chip({ title, selected, onPress }: { title: string; selected: boolean; onPress: () => void }) {
  const theme = useTheme();
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[
        styles.chip,
        { borderColor: theme.primary, backgroundColor: selected ? theme.primary : 'transparent' },
      ]}>
      <Text style={{ color: selected ? theme.onPrimary : theme.primary }}>{title}</Text>
    </Pressable>
  );
}

export function Field({ label, hint, ...props }: TextInputProps & { label: string; hint?: string }) {
  const theme = useTheme();
  return (
    <View style={styles.field}>
      <Label variant="small">{label}</Label>
      <TextInput
        accessibilityLabel={label}
        {...props}
        style={[
          styles.input,
          { color: theme.text, borderColor: theme.border, backgroundColor: theme.card },
        ]}
      />
      {hint ? <Label variant="small" tone="muted">{hint}</Label> : null}
    </View>
  );
}

export function Message({ text, onRetry }: { text: string; onRetry?: () => void }) {
  return (
    <View style={styles.field} accessibilityLiveRegion="polite">
      <Label tone="danger">{text}</Label>
      {onRetry ? <Button kind="secondary" title={strings.retry} onPress={onRetry} /> : null}
    </View>
  );
}

export function Loading({ text }: { text?: string }) {
  const theme = useTheme();
  return (
    <View style={[styles.loading, { backgroundColor: theme.background }]}>
      <ActivityIndicator size="large" color={theme.primary} />
      {text ? <Label style={styles.center}>{text}</Label> : null}
    </View>
  );
}

export const styles = StyleSheet.create({
  screen: { padding: 20, gap: 16, flexGrow: 1 },
  title: { fontSize: 28, fontWeight: '700' },
  heading: { fontSize: 19, fontWeight: '600' },
  body: { fontSize: 16, lineHeight: 24 },
  small: { fontSize: 14, lineHeight: 20 },
  card: { borderWidth: 1, borderRadius: 16, padding: 16, gap: 10 },
  button: {
    minHeight: 52, borderRadius: 26, borderWidth: 1.5, paddingHorizontal: 22, paddingVertical: 12,
    alignItems: 'center', justifyContent: 'center',
  },
  buttonText: { fontSize: 17, fontWeight: '600', textAlign: 'center' },
  chip: { borderWidth: 1, borderRadius: 24, paddingHorizontal: 14, minHeight: 48, justifyContent: 'center' },
  field: { gap: 6 },
  input: { borderWidth: 1, borderRadius: 12, padding: 14, fontSize: 16, minHeight: 50 },
  loading: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24, gap: 16 },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  center: { textAlign: 'center' },
});
