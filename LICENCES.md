# Licences

Instructions v1.0, rule E5: every library, font, icon and sound used by Samatryx Terminal is recorded here with its licence.
Nothing with an unknown licence is used. Ask before adding GPL or AGPL code. Update this file in the same commit that adds,
removes or upgrades a package.

Checked on 21 Dec 2026 from each package's own metadata (`node_modules/<package>/package.json` and Python package metadata).

## Browser app (frontend/gui)

| Package | Version | Licence | Used for |
|---|---|---|---|
| react, react-dom | 17.0.2 | MIT | The app |
| @mui/material | 5.18.0 | MIT | Buttons, fields, layout |
| @emotion/react, @emotion/styled | 11.14.0, 11.14.1 | MIT | Styles for MUI |
| @dnd-kit/core, @dnd-kit/sortable, @dnd-kit/utilities | 6.3.1, 10.0.0, 3.2.2 | MIT | Drag to reorder |
| lightweight-charts | 5.0.9 | Apache-2.0 | Price charts. Its NOTICE asks for TradingView attribution: the chart's attribution logo is kept on (`attributionLogo: true`) |
| lucide-react | 1.55.0 | ISC | Icons |
| react-toastify | 8.2.0 | MIT | Pop-up notices |
| web-vitals | 2.1.4 | Apache-2.0 | Page speed numbers (Create React App default) |

All 91 packages that reach the browser, sub-dependencies included, are under MIT (82), BSD-3-Clause (3), ISC (2), OFL-1.1 (2),
0BSD (1) or Apache-2.0 (1). None is GPL, AGPL or unknown.

Build and test tools that are not shipped to users: react-scripts 5.0.0 (MIT), @testing-library/react, jest-dom and user-event
(MIT).

## Fonts

| Font | Package | Licence |
|---|---|---|
| Plus Jakarta Sans | @fontsource-variable/plus-jakarta-sans 5.3.0 | SIL Open Font Licence 1.1 |
| JetBrains Mono | @fontsource-variable/jetbrains-mono 5.3.0 | SIL Open Font Licence 1.1 |

## Icons, images and logos

- Icons: lucide-react (ISC), see above.
- Samatryx logos, symbol, favicons, app icons and the link preview image (`frontend/gui/src/assets/brand/`, `frontend/gui/public/`):
  company brand assets supplied for Samatryx Terminal (rule E7). No NSE, BSE or other company logos are used.

## Sounds

No recorded sound files are used. The alert tones are generated in the browser with the Web Audio API (`frontend/gui/src/App.js`).

## Embedded third-party widgets

- TradingView market-quotes widgets (`globalCues.jsx`, `commodityDetails.jsx`): loaded from `s.tradingview.com` under TradingView's
  widget terms, with TradingView's branding and credit kept. Not a library we ship.

## Present but not used

- Bulma 0.9.3 (MIT) in `frontend/gui/public/bulma/`: no page links to it, but it is copied into the build. See "Questions" below.

## Server (backend, requirements.txt)

| Package | Version | Licence |
|---|---|---|
| Django | 5.2.18 | BSD-3-Clause |
| django-admin-interface | 0.32.0 | MIT |
| django-colorfield | 0.14.0 | MIT |
| django-cors-headers | 4.9.0 | MIT |
| whitenoise | 6.12.0 | MIT |
| gunicorn | 23.0.0 | MIT |
| psycopg2-binary | 2.9.12 | LGPL-3.0 with exceptions (see Questions) |
| redis | 5.2.1 | MIT |
| APScheduler | 3.11.2 | MIT |
| kiteconnect | 5.2.0 | MIT |
| pandas | 2.3.3 | BSD-3-Clause |
| numpy | 2.3.5 | BSD-3-Clause |
| requests | 2.34.2 | Apache-2.0 |
| urllib3 | 2.8.0 | MIT |
| certifi | 2026.10.23 | MPL-2.0 |
| charset-normalizer | 3.4.7 | MIT |
| idna | 3.20 | BSD-3-Clause |
| PyJWT | 2.15.1 | MIT |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause |
| pyOpenSSL | 26.4.0 | Apache-2.0 |
| cffi | 2.0.0 | MIT |
| pycparser | 2.23 | BSD-3-Clause |
| pyasn1 | 0.6.5 | BSD-2-Clause |
| pyasn1_modules | 0.4.2 | BSD-2-Clause |
| service-identity | 24.2.0 | MIT |
| Twisted | 26.10.0 | MIT |
| autobahn | 19.11.2 | MIT |
| txaio | 23.6.1 | MIT |
| Automat | 25.4.16 | MIT |
| constantly | 23.10.4 | MIT |
| hyperlink | 21.0.0 | MIT |
| Incremental | 24.11.0 | MIT |
| zope.interface | 8.0.1 | ZPL-2.1 |
| attrs | 26.1.0 | MIT |
| asgiref | 3.11.1 | BSD-3-Clause |
| sqlparse | 0.6.1 | BSD-3-Clause |
| python-dateutil | 2.9.0.post0 | Apache-2.0 OR BSD-3-Clause |
| pytz | 2026.1.post1 | MIT |
| tzdata | 2026.2 | Apache-2.0 |
| tzlocal | 5.3.1 | MIT |
| pillow | 13.0.0 | MIT-CMU |
| python-slugify | 8.0.4 | MIT |
| text-unidecode | 1.3 | Artistic-1.0 OR GPL-2.0-or-later (see Questions) |
| packaging | 26.2 | Apache-2.0 OR BSD-2-Clause |
| six | 1.17.0 | MIT |
| colorama | 0.4.6 | BSD-3-Clause |
| termcolor | 3.1.0 | MIT |
| tomli | 2.4.1 | MIT |
| typing_extensions | 4.15.0 | PSF-2.0 |

## Questions for Kiran

1. text-unidecode 1.3 comes in through django-admin-interface → python-slugify. It is dual-licensed: Artistic Licence 1.0 or GPL
   v2+. We would use it under the Artistic Licence. Is that acceptable, or should the admin theme be replaced?
2. psycopg2-binary (the Postgres driver) is LGPL-3.0 with exceptions. It is used unchanged as a separate library on the server and
   is not given to users. Is that acceptable?
3. Bulma 0.9.3 in `frontend/gui/public/bulma/` is not used. May it be deleted?
