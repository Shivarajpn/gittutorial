import { TurboModuleRegistry } from 'react-native';

import { ApiError } from '@/services/api';

const webClientId = process.env.EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID;

/** False in Expo Go, which does not contain Google's native sign-in code. */
export const googleAvailable =
  Boolean(webClientId) && TurboModuleRegistry.get('RNGoogleSignin') !== null;

/** Shows Google's account chooser. Returns null if the user closes it. */
export async function getGoogleIdToken(): Promise<string | null> {
  if (!googleAvailable) throw new ApiError('google_unavailable');
  // Imported here because the library fails to load without its native code.
  const { GoogleSignin } = await import('@react-native-google-signin/google-signin');
  try {
    GoogleSignin.configure({ webClientId });
    await GoogleSignin.hasPlayServices({ showPlayServicesUpdateDialog: true });
    // Forget the last account, so the user can always choose and the token is new.
    await GoogleSignin.signOut();
    const response = await GoogleSignin.signIn();
    if (response.type !== 'success') return null;
    if (response.data.idToken) return response.data.idToken;
  } catch {
    throw new ApiError('google_failed');
  }
  throw new ApiError('google_failed');
}
