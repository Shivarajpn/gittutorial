import Constants from 'expo-constants';
import { File } from 'expo-file-system';

import { type PendingRecording, saveTokens } from '@/services/storage';
import type { Attempt, DeletionProof, GoogleLogin, Prompt, Tokens, User } from '@/types/api';

const TIMEOUT_MS = 20_000;
const UPLOAD_TIMEOUT_MS = 120_000;

function baseUrl(): string {
  if (process.env.EXPO_PUBLIC_API_URL) return process.env.EXPO_PUBLIC_API_URL;
  // In development the backend runs on the same computer as Expo.
  const host = Constants.expoConfig?.hostUri?.split(':')[0];
  if (__DEV__ && host) return `http://${host}:8010`;
  throw new Error('EXPO_PUBLIC_API_URL is not set');
}

export class ApiError extends Error {
  constructor(
    readonly code: string,
    readonly status = 0,
  ) {
    super(code);
  }
}

export function errorCode(error: unknown): string {
  return error instanceof ApiError ? error.code : 'unknown';
}

let tokens: Tokens | null = null;
let refreshing: Promise<void> | null = null;
let signedOut: (() => void) | null = null;

export function onSignedOut(listener: () => void): () => void {
  signedOut = listener;
  return () => {
    signedOut = null;
  };
}

export async function setTokens(next: Tokens | null): Promise<void> {
  tokens = next;
  await saveTokens(next);
}

interface Options {
  method?: string;
  json?: unknown;
  /** Built again for each try, because a sent body cannot be reused. */
  form?: () => FormData;
  auth?: boolean;
}

async function send(path: string, { method = 'GET', json, form, auth = true }: Options) {
  const headers: Record<string, string> = {};
  if (json !== undefined) headers['Content-Type'] = 'application/json';
  if (auth && tokens) headers.Authorization = `Bearer ${tokens.access_token}`;
  const url = `${baseUrl()}/api/v1${path}`;
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), form ? UPLOAD_TIMEOUT_MS : TIMEOUT_MS);
  try {
    const body = form ? form() : json === undefined ? undefined : JSON.stringify(json);
    const response = await fetch(url, { method, headers, body, signal: abort.signal });
    return { status: response.status, text: await response.text() };
  } catch {
    throw new ApiError('network');
  } finally {
    clearTimeout(timer);
  }
}

function parse<T>({ status, text }: { status: number; text: string }): T {
  let data: unknown;
  try {
    data = text ? JSON.parse(text) : undefined;
  } catch {
    throw new ApiError('unknown', status);
  }
  if (status >= 200 && status < 300) return data as T;
  const detail = (data as { detail?: unknown } | undefined)?.detail;
  throw new ApiError(
    typeof detail === 'string' ? detail : status === 422 ? 'invalid_input' : 'unknown',
    status,
  );
}

/** Refresh tokens work once, so parallel requests must share one refresh. */
function refresh(): Promise<void> {
  refreshing ??= (async () => {
    const json = { refresh_token: tokens?.refresh_token };
    try {
      await setTokens(parse<Tokens>(await send('/auth/refresh', { method: 'POST', json, auth: false })));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        await setTokens(null);
        signedOut?.();
      }
      throw error;
    }
  })().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

async function request<T>(path: string, options: Options = {}): Promise<T> {
  const used = tokens?.access_token;
  let response = await send(path, options);
  if (response.status === 401 && options.auth !== false && tokens) {
    // Another request may already have refreshed the token.
    if (tokens.access_token === used) await refresh();
    response = await send(path, options);
  }
  return parse<T>(response);
}

const post = <T>(path: string, json: unknown, auth = true) =>
  request<T>(path, { method: 'POST', json, auth });

export const api = {
  login: (email: string, password: string) =>
    post<Tokens>('/auth/login', { email, password }, false),
  register: (details: object) => post<Tokens>('/auth/register', details, false),
  google: (details: GoogleLogin) => post<Tokens>('/auth/google', details, false),
  logout: async () => {
    if (tokens) await post<void>('/auth/logout', { refresh_token: tokens.refresh_token }, false);
  },
  me: () => request<User>('/auth/me'),
  updateMe: (json: object) => request<User>('/auth/me', { method: 'PUT', json }),
  deleteAccount: (proof: DeletionProof) => post<void>('/auth/me/delete', proof),
  prompts: () => request<Prompt[]>('/prompts'),
  attempt: (id: number) => request<Attempt>(`/attempts/${id}`),
  attempts: (limit: number, offset: number) =>
    request<Attempt[]>(`/attempts?limit=${limit}&offset=${offset}`),
  upload: (recording: PendingRecording) =>
    request<Attempt>('/attempts', {
      method: 'POST',
      form: () => {
        const form = new FormData();
        form.append('prompt_id', String(recording.promptId));
        form.append('client_id', recording.clientId);
        // Expo's fetch sends File objects. It does not support { uri, name, type }.
        form.append('audio', new File(recording.uri) as unknown as Blob, 'recording.m4a');
        return form;
      },
    }),
};
