import { en } from './en';

export const strings = en;

export const LANGUAGES: Record<string, string> = {
  ar: 'العربية', bn: 'বাংলা', de: 'Deutsch', en: 'English', es: 'Español', fr: 'Français',
  hi: 'हिन्दी', id: 'Bahasa Indonesia', it: 'Italiano', ja: '日本語', kn: 'ಕನ್ನಡ', ko: '한국어',
  ml: 'മലയാളം', mr: 'मराठी', pt: 'Português', ru: 'Русский', ta: 'தமிழ்', te: 'తెలుగు',
  th: 'ไทย', tr: 'Türkçe', ur: 'اردو', vi: 'Tiếng Việt', zh: '中文',
};

export function errorText(code: string | null): string {
  const errors: Record<string, string> = strings.errors;
  return (code && errors[code]) || strings.errors.unknown;
}
