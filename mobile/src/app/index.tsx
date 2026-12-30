import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { View } from 'react-native';

import { Button, Card, Chip, Label, Loading, Message, Screen, styles } from '@/components/ui';
import { useAuth } from '@/context/auth';
import { errorText, strings } from '@/i18n';
import { api, errorCode } from '@/services/api';
import { loadPending, type PendingRecording } from '@/services/storage';
import type { Level, Prompt } from '@/types/api';

const LEVELS: Level[] = ['beginner', 'intermediate', 'advanced'];

export default function Home() {
  const router = useRouter();
  const { user } = useAuth();
  const [prompts, setPrompts] = useState<Prompt[] | null>(null);
  const [level, setLevel] = useState<Level | null>(null);
  const [pending, setPending] = useState<PendingRecording | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setPending(await loadPending());
    try {
      setPrompts(await api.prompts());
    } catch (caught) {
      setError(errorText(errorCode(caught)));
    }
  }, []);

  useFocusEffect(useCallback(() => void load(), [load]));

  if (!prompts && !error) return <Loading />;
  const shown = (prompts ?? []).filter((prompt) => !level || prompt.level === level);
  const open = (id: number) => router.push({ pathname: '/prompt/[id]', params: { id } });
  return (
    <Screen>
      <Label variant="title">{strings.greeting.replace('{name}', user?.name ?? '')}</Label>
      <Label tone="muted">{strings.choosePrompt}</Label>
      <View style={styles.row}>
        <Button kind="secondary" title={strings.history} onPress={() => router.push('/history')} />
        <Button kind="secondary" title={strings.profile} onPress={() => router.push('/profile')} />
      </View>
      {error ? <Message text={error} onRetry={load} /> : null}
      {pending ? (
        <Card>
          <Label>{strings.unsent}</Label>
          <Button title={strings.continueUnsent} onPress={() => open(pending.promptId)} />
        </Card>
      ) : null}
      <View style={styles.row}>
        <Chip title={strings.all} selected={!level} onPress={() => setLevel(null)} />
        {LEVELS.map((item) => (
          <Chip key={item} title={strings[item]} selected={level === item} onPress={() => setLevel(item)} />
        ))}
      </View>
      {shown.map((prompt) => (
        <Card key={prompt.id}>
          <Label variant="small" tone="primary">{strings[prompt.level]}</Label>
          <Label variant="heading">{prompt.text}</Label>
          <Button title={strings.speak} onPress={() => open(prompt.id)} />
        </Card>
      ))}
    </Screen>
  );
}
