import {
  RecordingPresets, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioPlayer,
  useAudioPlayerStatus, useAudioRecorder, useAudioRecorderState,
} from 'expo-audio';
import { randomUUID } from 'expo-crypto';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { AppState, Linking, View } from 'react-native';

import { Button, Card, Label, Loading, Message, Screen, styles } from '@/components/ui';
import { errorText, strings } from '@/i18n';
import { api, errorCode } from '@/services/api';
import { keepRecording, loadPending, type PendingRecording } from '@/services/storage';
import type { Prompt } from '@/types/api';

const MAX_SECONDS = 60;

function Player({ uri }: { uri: string }) {
  const player = useAudioPlayer(uri);
  const status = useAudioPlayerStatus(player);
  const toggle = async () => {
    if (status.playing) return player.pause();
    if (status.didJustFinish || status.currentTime >= status.duration) await player.seekTo(0);
    player.play();
  };
  return (
    <Button kind="secondary" title={status.playing ? strings.pause : strings.listen} onPress={toggle} />
  );
}

export default function PromptScreen() {
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id: string }>();
  const promptId = Number(id);
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const recorderState = useAudioRecorderState(recorder, 250);
  const [prompt, setPrompt] = useState<Prompt | null>(null);
  const [recording, setRecording] = useState<PendingRecording | null>(null);
  const [phase, setPhase] = useState<'idle' | 'recording' | 'busy' | 'sending'>('idle');
  const [micBlocked, setMicBlocked] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tries, setTries] = useState(0);
  const stopping = useRef(false);

  useEffect(() => {
    let active = true;
    Promise.all([api.prompts(), loadPending()])
      .then(([prompts, pending]) => {
        if (!active) return;
        setPrompt(prompts.find((item) => item.id === promptId) ?? null);
        if (pending?.promptId === promptId) setRecording(pending);
      })
      .catch((caught: unknown) => active && setError(errorText(errorCode(caught))));
    return () => {
      active = false;
    };
  }, [promptId, tries]);

  const start = async () => {
    setError(null);
    setPhase('busy');
    try {
      const permission = await requestRecordingPermissionsAsync();
      setMicBlocked(!permission.granted);
      if (!permission.granted) return setPhase('idle');
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await recorder.prepareToRecordAsync();
      recorder.record();
      stopping.current = false;
      setPhase('recording');
    } catch {
      setError(strings.errors.recording_failed);
      setPhase('idle');
    }
  };

  const stop = async () => {
    if (stopping.current) return;
    stopping.current = true;
    setPhase('busy');
    try {
      await recorder.stop();
      await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
      if (!recorder.uri) throw new Error('no file');
      setRecording(await keepRecording(recorder.uri, promptId, randomUUID()));
    } catch {
      setError(strings.errors.recording_failed);
    }
    setPhase('idle');
  };

  const send = async () => {
    if (!recording) return;
    setError(null);
    setPhase('sending');
    try {
      const attempt = await api.upload(recording);
      router.replace({ pathname: '/results/[id]', params: { id: attempt.id } });
    } catch (caught) {
      setError(errorText(errorCode(caught)));
      setPhase('idle');
    }
  };

  const seconds = Math.min(MAX_SECONDS, Math.floor(recorderState.durationMillis / 1000));
  const autoStop = useEffectEvent(() => void stop());

  useEffect(() => {
    if (phase !== 'recording') return;
    const timer = setTimeout(() => autoStop(), MAX_SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [phase]);

  // Phones cut off the microphone in the background, so save what was recorded.
  useEffect(() => {
    if (phase !== 'recording') return;
    const listener = AppState.addEventListener('change', (state) => {
      if (state === 'background') autoStop();
    });
    return () => listener.remove();
  }, [phase]);

  if (!prompt) {
    if (!error) return <Loading />;
    const retry = () => {
      setError(null);
      setTries((count) => count + 1);
    };
    return (
      <Screen>
        <Message text={error} onRetry={retry} />
      </Screen>
    );
  }
  return (
    <Screen>
      <Card>
        <Label variant="small" tone="primary">{strings[prompt.level]}</Label>
        <Label variant="heading">{prompt.text}</Label>
      </Card>
      {phase === 'recording' ? (
        <View style={styles.field}>
          <Label variant="title" style={styles.center}>{`${seconds} / ${MAX_SECONDS}`}</Label>
          <Button title={strings.stop} onPress={stop} />
        </View>
      ) : recording ? (
        <>
          <Player key={recording.uri} uri={recording.uri} />
          <Button title={strings.send} onPress={send} busy={phase === 'sending'} />
          {phase === 'sending' ? <Label style={styles.center}>{strings.sending}</Label> : null}
          <Button kind="secondary" title={strings.recordAgain} onPress={start} disabled={phase !== 'idle'} />
        </>
      ) : (
        <Button title={strings.record} onPress={start} busy={phase === 'busy'} />
      )}
      {micBlocked ? (
        <Card>
          <Label>{strings.micNeeded}</Label>
          <Button kind="secondary" title={strings.openSettings} onPress={() => Linking.openSettings()} />
        </Card>
      ) : null}
      {error ? <Message text={error} /> : null}
      <Label variant="small" tone="muted">{strings.recordingNote}</Label>
    </Screen>
  );
}
