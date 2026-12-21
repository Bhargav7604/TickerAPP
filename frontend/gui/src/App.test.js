import { render, screen } from '@testing-library/react';
import App, { visitorPage } from './App';

afterEach(() => window.history.replaceState(null, '', '/'));

test('visitors who are not signed in see the landing page first', async () => {
  render(<App />);
  expect(await screen.findByRole('heading', { level: 1, name: /See the market/ })).toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: /Get started|Create my account/ })[0]).toHaveAttribute('href', '#signup');
  expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '#signin');
});

test('#signin opens the sign-in form and #signup the sign-up form', () => {
  window.history.replaceState(null, '', '/#signin');
  const { unmount } = render(<App />);
  expect(screen.getByRole('heading', { name: 'Sign in to Samatryx Terminal' })).toBeInTheDocument();
  unmount();
  window.history.replaceState(null, '', '/#signup');
  render(<App />);
  expect(screen.getByRole('heading', { name: 'Create your Samatryx Terminal account' })).toBeInTheDocument();
});

test('which page a visitor sees, by the address', () => {
  expect(visitorPage('')).toBe('landing');
  expect(visitorPage('#home')).toBe('landing');
  expect(visitorPage('#signup')).toBe('signup');
  expect(visitorPage('#signin')).toBe('signin');
  expect(visitorPage('#equity')).toBe('signin');   // a saved link to a terminal page asks for sign-in
});
