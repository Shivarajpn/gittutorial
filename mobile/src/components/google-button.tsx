import { GoogleSigninButton } from '@react-native-google-signin/google-signin';
import { StyleSheet, useColorScheme } from 'react-native';

interface Props {
  onPress: () => void;
  disabled: boolean;
}

/** Google's own button. Load it lazily, and only when googleAvailable is true. */
export default function GoogleButton({ onPress, disabled }: Props) {
  const dark = useColorScheme() === 'dark';
  return (
    <GoogleSigninButton
      size={GoogleSigninButton.Size.Wide}
      color={dark ? 'dark' : 'light'}
      onPress={onPress}
      disabled={disabled}
      style={styles.button}
    />
  );
}

const styles = StyleSheet.create({ button: { alignSelf: 'center' } });
