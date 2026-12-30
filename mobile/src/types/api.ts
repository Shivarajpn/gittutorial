export type Level = 'beginner' | 'intermediate' | 'advanced';

export interface Prompt {
  id: number;
  text: string;
  topic: string;
  level: Level;
}

export interface User {
  id: number;
  email: string;
  name: string;
  native_language: string;
  has_password: boolean;
}

export interface Tokens {
  access_token: string;
  refresh_token: string;
}

export interface GoogleLogin {
  id_token: string;
  native_language?: string;
  is_adult?: boolean;
}

/** Password accounts confirm with the password, Google accounts with a new ID token. */
export type DeletionProof = { password: string } | { id_token: string };

export interface WordScore {
  word: string;
  score: number;
}

export interface Correction {
  original: string;
  corrected: string;
  explanation: string;
}

export interface Feedback {
  is_demo: boolean;
  pronunciation: number;
  fluency: number;
  prosody: number | null;
  grammar: number;
  vocabulary: number;
  summary: string;
  filler_words: Record<string, number>;
  word_scores: WordScore[];
  corrections: Correction[];
}

export interface Attempt {
  id: number;
  client_id: string;
  status: 'processing' | 'completed' | 'failed';
  error_code: string | null;
  transcript: string | null;
  duration_seconds: number | null;
  created_at: string;
  prompt: Prompt;
  feedback: Feedback | null;
}
