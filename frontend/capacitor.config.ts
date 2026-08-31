import type { CapacitorConfig } from '@capacitor/cli'

const developmentServerUrl = process.env.CAPACITOR_SERVER_URL?.trim()

const config: CapacitorConfig = {
  appId: 'com.ruijui.yoga',
  appName: '瑜伽私教',
  webDir: 'dist',
  bundledWebRuntime: false,
  server: developmentServerUrl
    ? {
        url: developmentServerUrl,
        cleartext: developmentServerUrl.startsWith('http://'),
      }
    : undefined,
  android: {
    buildOptions: {
      releaseType: 'AAB',
    },
  },
}

export default config
