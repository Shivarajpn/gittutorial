import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Switch, View } from 'react-native';

import { LanguagePicker } from '@/components/language-picker';
import { Button, Field, Label, Message, Screen, styles } from '@/components/ui';
import { useAuth } from '@/context/auth';
import { errorText, strings } from '@/i18n';
import { errorCode } from '@/services/api';

export default function Register() {
  const router = useRouter();
  const { register } = useAuth();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [language, setLanguage] = useState('en');
  const [adult, setAdult] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await register({
        name: name.trim(), email: email.trim(), password, native_language: language, is_adult: adult,
      });
    } catch (caught) {
      setError(errorText(errorCode(caught)));
      setBusy(false);
    }
  };

  const ready = name.trim() && email.trim() && password.length >= 8 && adult;
  return (
    <Screen>
      <Label variant="title">{strings.register}</Label>
      <Field label={strings.name} value={name} onChangeText={setName} maxLength={100} autoComplete="name" />
      <Field label={strings.email} value={email} onChangeText={setEmail} autoCapitalize="none"
        autoComplete="email" keyboardType="email-address" />
      <Field label={strings.password} hint={strings.passwordHint} value={password}
        onChangeText={setPassword} secureTextEntry autoComplete="new-password" />
      <LanguagePicker value={language} onChange={setLanguage} />
      <View style={styles.row}>
        <Switch accessibilityLabel={strings.adult} value={adult} onValueChange={setAdult} />
        <Label>{strings.adult}</Label>
      </View>
      {error ? <Message text={error} /> : null}
      <Button title={strings.register} onPress={submit} busy={busy} disabled={!ready} />
      <Button kind="secondary" title={strings.haveAccount} onPress={() => router.back()} />
    </Screen>
  );
}
