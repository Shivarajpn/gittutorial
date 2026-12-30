import { View } from 'react-native';

import { Chip, Label, styles } from '@/components/ui';
import { LANGUAGES, strings } from '@/i18n';

export function LanguagePicker({ value, onChange }: { value: string; onChange: (code: string) => void }) {
  return (
    <View style={styles.field}>
      <Label variant="small">{strings.nativeLanguage}</Label>
      <Label variant="small" tone="muted">{strings.nativeLanguageHint}</Label>
      <View style={styles.row}>
        {Object.entries(LANGUAGES).map(([code, name]) => (
          <Chip key={code} title={name} selected={code === value} onPress={() => onChange(code)} />
        ))}
      </View>
    </View>
  );
}
