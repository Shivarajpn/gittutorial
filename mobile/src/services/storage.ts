import { File, Paths } from 'expo-file-system';
import * as SecureStore from 'expo-secure-store';

import type { Tokens } from '@/types/api';

/** A recording kept on the phone until its feedback has arrived. */
export interface PendingRecording {
  uri: string;
  promptId: number;
  clientId: string;
}

async function read<T>(key: string): Promise<T | null> {
  try {
    const value = await SecureStore.getItemAsync(key);
    return value ? (JSON.parse(value) as T) : null;
  } catch {
    return null;
  }
}

function write(key: string, value: unknown): Promise<void> {
  return value === null
    ? SecureStore.deleteItemAsync(key)
    : SecureStore.setItemAsync(key, JSON.stringify(value));
}

export const loadTokens = () => read<Tokens>('tokens');
export const saveTokens = (tokens: Tokens | null) => write('tokens', tokens);

function removeFile(uri: string): void {
  try {
    const file = new File(uri);
    if (file.exists) file.delete();
  } catch {
    // A leftover file must not stop the user from continuing.
  }
}

export async function loadPending(): Promise<PendingRecording | null> {
  const pending = await read<PendingRecording>('pending');
  return pending && new File(pending.uri).exists ? pending : null;
}

/** Copy a new recording out of the cache, which Android may clear at any time. */
export async function keepRecording(
  cacheUri: string,
  promptId: number,
  clientId: string,
): Promise<PendingRecording> {
  const previous = await read<PendingRecording>('pending');
  const target = new File(Paths.document, `${clientId}.m4a`);
  await new File(cacheUri).copy(target);
  const pending = { uri: target.uri, promptId, clientId };
  await write('pending', pending);
  if (previous) removeFile(previous.uri);
  removeFile(cacheUri);
  return pending;
}

export async function clearPending(): Promise<void> {
  const pending = await read<PendingRecording>('pending');
  await write('pending', null);
  if (pending) removeFile(pending.uri);
}
