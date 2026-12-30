import { useLocalSearchParams, useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';

import { Button, Card, Label, Loading, Message, Screen, styles } from '@/components/ui';
import { useTheme } from '@/hooks/use-theme';
import { errorText, strings } from '@/i18n';
import { api, errorCode } from '@/services/api';
import { clearPending, loadPending } from '@/services/storage';
import type { Attempt, Feedback } from '@/types/api';

const POLL_MS = 2000;
const LOW_SCORE = 70;

function Scores({ feedback }: { feedback: Feedback }) {
  const rows: [string, number | null][] = [
    [strings.pronunciation, feedback.pronunciation],
    [strings.fluency, feedback.fluency],
    [strings.prosody, feedback.prosody],
    [strings.grammar, feedback.grammar],
    [strings.vocabulary, feedback.vocabulary],
  ];
  const theme = useTheme();
  return (
    <Card>
      {rows.map(([name, score]) =>
        score === null ? null : (
          <View key={name} accessible accessibilityLabel={`${name}: ${score} / 100`} style={styles.field}>
            <View style={[styles.row, { justifyContent: 'space-between' }]}>
              <Label>{name}</Label>
              <Label variant="heading">{score}</Label>
            </View>
            <View style={{ height: 8, borderRadius: 4, backgroundColor: theme.soft }}>
              <View style={{ height: 8, borderRadius: 4, width: `${score}%`, backgroundColor: theme.primary }} />
            </View>
          </View>
        ),
      )}
    </Card>
  );
}

function Details({ attempt, feedback }: { attempt: Attempt; feedback: Feedback }) {
  const theme = useTheme();
  const fillers = Object.entries(feedback.filler_words);
  return (
    <>
      {feedback.is_demo ? <Label tone="warning">{strings.sample}</Label> : null}
      <Label>{feedback.summary}</Label>
      <Scores feedback={feedback} />
      <Card>
        <Label variant="heading">{strings.whatYouSaid}</Label>
        <Label>
          {feedback.word_scores.length
            ? feedback.word_scores.map(({ word, score }, index) => (
                <Text key={index}
                  style={score < LOW_SCORE ? { color: theme.warning, textDecorationLine: 'underline' } : null}>
                  {`${word} `}
                </Text>
              ))
            : attempt.transcript}
        </Label>
        <Label variant="small" tone="muted">{strings.wordsHint}</Label>
        <Label variant="small" tone="muted">{strings.scoringNote}</Label>
      </Card>
      <Card>
        <Label variant="heading">{strings.corrections}</Label>
        {feedback.corrections.length === 0 ? <Label>{strings.noCorrections}</Label> : null}
        {feedback.corrections.map((item, index) => (
          <View key={index} style={styles.field}>
            <Label tone="danger" style={{ textDecorationLine: 'line-through' }}>{item.original}</Label>
            <Label tone="primary">{item.corrected}</Label>
            <Label variant="small" tone="muted">{item.explanation}</Label>
          </View>
        ))}
      </Card>
      {fillers.length ? (
        <Card>
          <Label variant="heading">{strings.fillers}</Label>
          <Label>{fillers.map(([word, count]) => `${word} × ${count}`).join(', ')}</Label>
        </Card>
      ) : null}
    </>
  );
}

export default function Results() {
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id: string }>();
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [canResend, setCanResend] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const next = await api.attempt(Number(id));
      const pending = await loadPending();
      const isPending = pending?.clientId === next.client_id;
      if (next.status === 'completed' && isPending) await clearPending();
      setCanResend(next.status === 'failed' && isPending);
      setAttempt(next);
      setError(null);
    } catch (caught) {
      setError(errorText(errorCode(caught)));
    }
  }, [id]);

  const waiting = !error && (!attempt || attempt.status === 'processing');
  useEffect(() => {
    if (!waiting) return;
    const timer = setTimeout(load, attempt ? POLL_MS : 0);
    return () => clearTimeout(timer);
  }, [attempt, load, waiting]);

  if (error) {
    return (
      <Screen>
        <Message text={error} onRetry={load} />
      </Screen>
    );
  }
  if (!attempt || attempt.status === 'processing') {
    return <Loading text={`${strings.analysing}\n${strings.analysingHint}`} />;
  }
  const openPrompt = () =>
    router.replace({ pathname: '/prompt/[id]', params: { id: attempt.prompt.id } });
  return (
    <Screen>
      <Label variant="heading">{attempt.prompt.text}</Label>
      {attempt.feedback ? (
        <Details attempt={attempt} feedback={attempt.feedback} />
      ) : (
        <Message text={errorText(attempt.error_code)} />
      )}
      {canResend ? <Button title={strings.sendAgain} onPress={openPrompt} /> : null}
      {!canResend ? <Button kind="secondary" title={strings.recordAgain} onPress={openPrompt} /> : null}
      <Button kind="secondary" title={strings.tryAnother} onPress={() => router.dismissTo('/')} />
    </Screen>
  );
}
