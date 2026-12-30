import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';

import { Loading, Message, Screen } from '@/components/ui';
import { AuthProvider, useAuth } from '@/context/auth';
import { useTheme } from '@/hooks/use-theme';
import { strings } from '@/i18n';

function Navigation() {
  const { user, status, retry } = useAuth();
  const theme = useTheme();
  if (status === 'loading') return <Loading />;
  if (status === 'offline') {
    return (
      <Screen>
        <Message text={strings.errors.network} onRetry={retry} />
      </Screen>
    );
  }
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: theme.background },
        headerTintColor: theme.text,
        headerShadowVisible: false,
      }}>
      <Stack.Protected guard={user !== null}>
        <Stack.Screen name="index" options={{ title: strings.appName }} />
        <Stack.Screen name="prompt/[id]" options={{ title: strings.speak }} />
        <Stack.Screen name="results/[id]" options={{ title: strings.results }} />
        <Stack.Screen name="history" options={{ title: strings.history }} />
        <Stack.Screen name="profile" options={{ title: strings.profile }} />
      </Stack.Protected>
      <Stack.Protected guard={user === null}>
        <Stack.Screen name="login" options={{ title: '' }} />
        <Stack.Screen name="register" options={{ title: '' }} />
      </Stack.Protected>
    </Stack>
  );
}

export default function RootLayout() {
  return (
    <AuthProvider>
      <StatusBar style="auto" />
      <Navigation />
    </AuthProvider>
  );
}
