# Market Sentiment iPhone App

Expo React Native MVP for the News Sentiment Scanner backend.

## Setup

```bash
npm install
```

Configure the backend URL:

```bash
export EXPO_PUBLIC_API_BASE_URL=http://localhost:8000
```

Optional public app key, only if the backend has `API_APP_KEY` set:

```bash
export EXPO_PUBLIC_APP_KEY=public-preview-key
```

## Run

```bash
npx expo start
```

Open the app in an iOS simulator or Expo development build. The default scan request is:

```json
{ "symbol": null, "query": "US stock market news sentiment today", "detail": true }
```

## Build

```bash
npx expo-doctor
npx eas build --platform ios --profile preview
```

Replace the placeholder EAS project id in `app.json` after running EAS project setup, and replace the backend URL placeholders in `eas.json` before TestFlight.

## App Store Review Notes

The app is free, requires no account, does not connect to brokers, does not execute trades, and does not provide financial advice or buy/sell signals. Review flow: open app, tap `Scan Market`, wait for the market-context sentiment result.
