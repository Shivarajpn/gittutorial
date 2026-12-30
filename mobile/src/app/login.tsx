import { useRouter } from 'expo-router';
import { useState } from 'react';

import { Button, Field, Label, Message, Screen } from '@/components/ui';
import { useAuth } from '@/context/auth';
import { errorText, strings } from '@/i18n';
import { errorCode } from '@/services/api';

export default function Login() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await login(email.trim(), password);
    } catch (caught) {
      setError(errorText(errorCode(caught)));
      setBusy(false);
    }
  };

  return (
    <Screen>
      <Label variant="title" tone="primary">{strings.appName}</Label>
      <Label tone="muted">{strings.tagline}</Label>
      <Field label={strings.email} value={email} onChangeText={setEmail} autoCapitalize="none"
        autoComplete="email" keyboardType="email-address" />
      <Field label={strings.password} value={password} onChangeText={setPassword} secureTextEntry
        autoComplete="current-password" />
      {error ? <Message text={error} /> : null}
      <Button title={strings.login} onPress={submit} busy={busy} disabled={!email || !password} />
      <Button kind="secondary" title={strings.needAccount} onPress={() => router.push('/register')} />
    </Screen>
  );
}
