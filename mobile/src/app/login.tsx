import { useRouter } from 'expo-router';
import { lazy, Suspense, useState } from 'react';
import { Switch, View } from 'react-native';

import { LanguagePicker } from '@/components/language-picker';
import { Button, Field, Label, Message, Screen, styles } from '@/components/ui';
import { useAuth } from '@/context/auth';
import { errorText, strings } from '@/i18n';
import { errorCode } from '@/services/api';
import { getGoogleIdToken, googleAvailable } from '@/services/google';

const GoogleButton = lazy(() => import('@/components/google-button'));

export default function Login() {
  const router = useRouter();
  const { login, loginWithGoogle } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  /** Set when a Google user is new and still has to confirm their age. */
  const [newGoogleToken, setNewGoogleToken] = useState<string | null>(null);
  const [language, setLanguage] = useState('en');
  const [adult, setAdult] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (caught) {
      setError(errorText(errorCode(caught)));
    }
    setBusy(false);
  };

  const startGoogle = async () => {
    const token = await getGoogleIdToken();
    if (!token) return;
    try {
      await loginWithGoogle({ id_token: token });
    } catch (caught) {
      if (errorCode(caught) !== 'signup_required') throw caught;
      setNewGoogleToken(token);
    }
  };

  const finishGoogle = async (token: string) => {
    try {
      await loginWithGoogle({ id_token: token, native_language: language, is_adult: adult });
    } catch (caught) {
      // Google's token lasts an hour. Go back so the user can get a new one.
      if (errorCode(caught) === 'invalid_google_token') setNewGoogleToken(null);
      throw caught;
    }
  };

  if (newGoogleToken) {
    return (
      <Screen>
        <Label variant="title">{strings.almostDone}</Label>
        <LanguagePicker value={language} onChange={setLanguage} />
        <View style={styles.row}>
          <Switch accessibilityLabel={strings.adult} value={adult} onValueChange={setAdult} />
          <Label>{strings.adult}</Label>
        </View>
        {error ? <Message text={error} /> : null}
        <Button title={strings.register} busy={busy} disabled={!adult}
          onPress={() => run(() => finishGoogle(newGoogleToken))} />
        <Button kind="secondary" title={strings.cancel} disabled={busy}
          onPress={() => setNewGoogleToken(null)} />
      </Screen>
    );
  }

  return (
    <Screen>
      <Label variant="title" tone="primary">{strings.appName}</Label>
      <Label tone="muted">{strings.tagline}</Label>
      <Field label={strings.email} value={email} onChangeText={setEmail} autoCapitalize="none"
        autoComplete="email" keyboardType="email-address" />
      <Field label={strings.password} value={password} onChangeText={setPassword} secureTextEntry
        autoComplete="current-password" />
      {error ? <Message text={error} /> : null}
      <Button title={strings.login} busy={busy} disabled={!email || !password}
        onPress={() => run(() => login(email.trim(), password))} />
      {googleAvailable ? (
        <Suspense fallback={null}>
          <GoogleButton onPress={() => run(startGoogle)} disabled={busy} />
        </Suspense>
      ) : null}
      <Button kind="secondary" title={strings.needAccount} onPress={() => router.push('/register')} />
    </Screen>
  );
}
