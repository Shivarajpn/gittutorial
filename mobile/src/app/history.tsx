import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Pressable } from 'react-native';

import { Button, Card, Label, Loading, Message, Screen } from '@/components/ui';
import { errorText, strings } from '@/i18n';
import { api, errorCode } from '@/services/api';
import type { Attempt } from '@/types/api';

const PAGE = 20;

function summary(attempt: Attempt): string {
  if (attempt.status === 'processing') return strings.processing;
  if (!attempt.feedback) return strings.failed;
  const { pronunciation, fluency, is_demo } = attempt.feedback;
  const scores = `${strings.pronunciation} ${pronunciation} · ${strings.fluency} ${fluency}`;
  return is_demo ? strings.sample : scores;
}

export default function History() {
  const router = useRouter();
  const [attempts, setAttempts] = useState<Attempt[] | null>(null);
  const [more, setMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (offset: number) => {
    setError(null);
    try {
      const page = await api.attempts(PAGE, offset);
      setAttempts((current) => (offset ? [...(current ?? []), ...page] : page));
      setMore(page.length === PAGE);
    } catch (caught) {
      setError(errorText(errorCode(caught)));
    }
  }, []);

  useFocusEffect(useCallback(() => void load(0), [load]));

  if (!attempts && !error) return <Loading />;
  return (
    <Screen>
      {error ? <Message text={error} onRetry={() => load(0)} /> : null}
      {attempts?.length === 0 ? <Label tone="muted">{strings.noHistory}</Label> : null}
      {attempts?.map((attempt) => (
        <Pressable key={attempt.id} accessibilityRole="button"
          onPress={() => router.push({ pathname: '/results/[id]', params: { id: attempt.id } })}>
          <Card>
            <Label variant="small" tone="muted">{new Date(attempt.created_at).toLocaleString()}</Label>
            <Label>{attempt.prompt.text}</Label>
            <Label variant="small" tone="primary">{summary(attempt)}</Label>
          </Card>
        </Pressable>
      ))}
      {more ? (
        <Button kind="secondary" title={strings.loadMore} onPress={() => load(attempts?.length ?? 0)} />
      ) : null}
    </Screen>
  );
}
