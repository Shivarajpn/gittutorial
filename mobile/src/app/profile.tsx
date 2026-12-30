import { useState } from 'react';

import { LanguagePicker } from '@/components/language-picker';
import { Button, Card, Field, Label, Message, Screen } from '@/components/ui';
import { useAuth } from '@/context/auth';
import { errorText, strings } from '@/i18n';
import { errorCode } from '@/services/api';
import { getGoogleIdToken } from '@/services/google';

export default function Profile() {
  const { user, updateUser, logout, deleteAccount } = useAuth();
  const [name, setName] = useState(user?.name ?? '');
  const [language, setLanguage] = useState(user?.native_language ?? 'en');
  const [deleting, setDeleting] = useState(false);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<void>, onDone?: () => void) => {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      await action();
      onDone?.();
    } catch (caught) {
      setError(errorText(errorCode(caught)));
    }
    setBusy(false);
  };

  const confirmDelete = async () => {
    if (user?.has_password) return deleteAccount({ password });
    const token = await getGoogleIdToken();
    if (token) await deleteAccount({ id_token: token });
  };

  return (
    <Screen>
      <Label tone="muted">{user?.email}</Label>
      <Field label={strings.name} value={name} onChangeText={setName} maxLength={100} />
      <LanguagePicker value={language} onChange={setLanguage} />
      {error ? <Message text={error} /> : null}
      {saved ? <Label tone="primary">{strings.saved}</Label> : null}
      <Button title={strings.save} busy={busy} disabled={!name.trim()}
        onPress={() => run(() => updateUser({ name: name.trim(), native_language: language }), () => setSaved(true))} />
      <Button kind="secondary" title={strings.logout} disabled={busy} onPress={() => run(logout)} />
      {deleting ? (
        <Card>
          <Label>{strings.deleteWarning}</Label>
          <Label>{user?.has_password ? strings.deleteWithPassword : strings.deleteWithGoogle}</Label>
          {user?.has_password ? (
            <Field label={strings.password} value={password} onChangeText={setPassword} secureTextEntry />
          ) : null}
          <Button kind="danger" title={strings.deleteAccount} busy={busy}
            disabled={user?.has_password && !password} onPress={() => run(confirmDelete)} />
          <Button kind="secondary" title={strings.cancel} onPress={() => setDeleting(false)} />
        </Card>
      ) : (
        <Button kind="danger" title={strings.deleteAccount} onPress={() => setDeleting(true)} />
      )}
    </Screen>
  );
}
