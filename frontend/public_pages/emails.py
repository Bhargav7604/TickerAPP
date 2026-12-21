"""Welcome sequence for newsletter subscribers (21 Dec 2026): five plain-text emails on day 0, 2, 4, 7 and 10.

Each email: subject (<= 60 chars), preheader (<= 90 chars), paragraphs (90-180 words in all) and one call to action whose
path is a page on this site. The sending code adds the unsubscribe line and the risk line, so they are not written here.
Wording describes the market and never gives buy or sell advice; no profit claims.
"""

SIGN_OFF = "The Samatryx Terminal team"

WELCOME = [
    {"day": 0,
     "subject": "Your expiry-day checklist is here",
     "preheader": "A printable list of what to check on expiry day, and how to use it.",
     "paragraphs": [
         "Hello, and thank you for joining the Samatryx Terminal newsletter.",
         "Here is the expiry-day checklist you asked for. It is a printable list for index option traders, from the night "
         "before to the diary after the close.",
         "How to use it: print a fresh copy for each expiry day. NIFTY weekly options expire on Tuesday and SENSEX weekly "
         "options on Thursday. Before 09:15 IST, write your own loss limit and your risk per trade on the sheet. After the "
         "close, fill in the diary while the day is fresh.",
         "Over a few expiries, the diary shows your own habits more clearly than memory does.",
         "In the next email: how to read open interest in the option chain.",
         SIGN_OFF,
     ],
     "cta": {"label": "Open the checklist", "path": "/free/expiry-day-checklist/"}},
    {"day": 2,
     "subject": "How to read the option chain in five minutes",
     "preheader": "Open interest by strike, how it changes and the put–call ratio, in plain words.",
     "paragraphs": [
         "The option chain lists every strike for one expiry, with calls on one side and puts on the other.",
         "Open interest is the number of contracts still open at a strike. Three things are worth reading: where the largest "
         "call and put open interest sits, how it changes through the day, and the put–call ratio with its expiry and time.",
         "Open interest describes positions that are open. It does not tell you which way the index will move next.",
         "In Samatryx Terminal, option open interest is recorded every 3 minutes and every figure shows its time. When the "
         "market is closed, you see the last values with their time, never 0.",
         "The guide walks through each column with examples.",
         SIGN_OFF,
     ],
     "cta": {"label": "Read the option chain guide", "path": "/guides/open-interest-option-chain/"}},
    {"day": 4,
     "subject": "What the straddle price tells you",
     "preheader": "The call plus put premium at one strike, and why it shrinks on expiry day.",
     "paragraphs": [
         "A straddle is a call and a put at the same strike. Add their premiums at the strike nearest the index and you get "
         "the at-the-money straddle price.",
         "It is a common rough guide to the size of move the market is pricing before expiry. It says nothing about direction.",
         "On expiry day the straddle usually shrinks fast as time value runs out. Watching it through the day shows how the "
         "market's pricing changes.",
         "Samatryx Terminal records the at-the-money straddle of each option index every minute, for its three nearest "
         "expiries. You can also set an alert on a straddle level of your own.",
         SIGN_OFF,
     ],
     "cta": {"label": "Read the straddle guide", "path": "/guides/straddle-price-expected-move/"}},
    {"day": 7,
     "subject": "Your limits, written down before the open",
     "preheader": "A daily loss limit, your risk per trade, and alerts that state plain facts.",
     "paragraphs": [
         "A limit decided in the middle of a fast market is hard to keep.",
         "Two numbers help: your loss limit for the day and the most you will risk on one trade. Write both down before "
         "09:15 IST. Decide in advance what you will do when a limit is reached.",
         "Alerts can do some of the watching. In Samatryx Terminal you can be alerted when price crosses yesterday's high or "
         "low, when it crosses a level you set, or when the straddle crosses your level. Each alert states the price and the "
         "time, in the app, on Telegram and by email.",
         "Alerts report facts. What you do next is your own decision.",
         SIGN_OFF,
     ],
     "cta": {"label": "See how price alerts work", "path": "/tools/price-alerts/"}},
    {"day": 10,
     "subject": "Plans, prices and how to start",
     "preheader": "₹1,999 a month, or ₹1,500 a month for 12 months, plus GST. Every tool in both plans.",
     "paragraphs": [
         "Over the last ten days we covered the checklist, the option chain, the straddle price and your own limits. All of "
         "it sits on one screen in Samatryx Terminal.",
         "There are two plans with the same tools. Monthly is ₹1,999 a month plus 18% GST, which is ₹2,358.82. The 12-month "
         "plan is ₹1,500 a month before GST, paid once as ₹21,240 with GST.",
         "Online payment opens soon. You can create your account today and confirm your email. If a partner academy gave you "
         "a coupon, enter it after you sign up.",
         "Samatryx Terminal describes the market. It never tells you what to buy or sell.",
         "Questions? WhatsApp us on +91 96065 68676.",
         SIGN_OFF,
     ],
     "cta": {"label": "See plans and pricing", "path": "/pricing/"}},
]
