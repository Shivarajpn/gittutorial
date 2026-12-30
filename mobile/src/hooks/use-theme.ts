import { useColorScheme } from 'react-native';

const light = {
  background: '#F6FBF9', card: '#FFFFFF', text: '#10231D', muted: '#53665F', border: '#D5E5DF',
  primary: '#0B7A5C', onPrimary: '#FFFFFF', soft: '#DDF5EC', danger: '#B3261E', warning: '#8A5300',
};

const dark: typeof light = {
  background: '#0D1714', card: '#16231F', text: '#EAF5F1', muted: '#A3B8B0', border: '#2B3D37',
  primary: '#5FDDB4', onPrimary: '#06281D', soft: '#17382E', danger: '#FFB4AB', warning: '#FFC46B',
};

export function useTheme(): typeof light {
  return useColorScheme() === 'dark' ? dark : light;
}
