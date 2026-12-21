import React from 'react';
import ReactDOM from 'react-dom';
import './index.css';
import App from './App';
import reportWebVitals from './reportWebVitals';
import { ThemeProvider } from './theme';
import '@fontsource-variable/plus-jakarta-sans';
import '@fontsource-variable/jetbrains-mono';
import { migrateStorageKeys } from './storageKeys';

migrateStorageKeys();   // C9: before any screen reads its saved settings

// Sample data is compiled in only for explicitly enabled local design builds.
const Root = process.env.REACT_APP_DESIGN_PREVIEW === 'true'
  && new URLSearchParams(window.location.search).get('preview') === 'design'
  ? require('./designPreview').default : App;

ReactDOM.render(
  <React.StrictMode>
    <ThemeProvider><Root /></ThemeProvider>
  </React.StrictMode>,
  document.getElementById('root')
);

// If you want to start measuring performance in your app, pass a function
// to log results (for example: reportWebVitals(console.log))
// or send to an analytics endpoint. Learn more: https://bit.ly/CRA-vitals
reportWebVitals();

// C4: installable on a phone. Only the built site registers it, so local development is never served stale files.
if (process.env.NODE_ENV === 'production' && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js').catch(() => {}); });
}
