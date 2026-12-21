"""Marketing pages (21 Dec 2026): the ad landing page, the lead magnet and the thank-you page. The ad page and the
thank-you page are noindex; the checklist may be listed by search engines.

/start/ carries the same promise as the ads in marketing/ads.md: "NIFTY option chain, OI and straddles on one screen".
The template adds the short lead form (name, mobile/WhatsApp, email, what you trade, consent) and the WhatsApp button.
Expiry weekdays checked against master_contract.csv and session times against backend/market_hours.py on 21 Dec 2026.
"""
from .pages import AUTHOR, NSE_HOLIDAYS, PRICE_TABLE, SEBI_STUDY, SIGNUP, UPDATED

START = {
    "path": "/start/",
    "kind": "landing",
    "nav": "Start",
    "title": "NIFTY option chain, OI and straddles",
    "description": "See NIFTY, BANKNIFTY and SENSEX open interest, straddle prices and live charts on one screen, each "
                   "figure timed. ₹1,999 a month plus GST. Not advice.",
    "intent": "transactional",
    "h1": "NIFTY option chain, OI and straddles on one screen",
    "lead": "See open interest by strike, straddle prices, market lights and live charts for NIFTY, BANKNIFTY and SENSEX in one "
            "calm screen, with every figure timed. ₹1,999 a month plus GST. Market data, not advice.",
    "proof": ["Open interest recorded every 3 minutes",
              "Every screen shows the time of its data",
              "Describes the market; no tips or calls"],
    "cta": SIGNUP,
    "summary": "Samatryx Terminal is a market-data web app for traders of Indian index options. It puts the NIFTY, BANKNIFTY "
               "and SENSEX option chain, open interest, straddle prices and live charts on one screen, on the web and phone. "
               "It costs ₹1,999 a month plus GST and never gives buy or sell advice.",
    "sections": [
        {"h2": "What will you see on one screen?",
         "answer": "You see open interest by strike for the expiry you pick, recorded every 3 minutes, with the put–call ratio "
                   "and its time. Next to it are the at-the-money straddle price through the day, the index spot and futures, "
                   "the day's levels, a plain-words market light and live charts.",
         "blocks": [{"type": "list", "items": [
             "Option chain with call and put open interest by strike",
             "Straddle chart: call plus put premium, minute by minute",
             "Market light: Signals mostly agree, Mixed signals or High-risk conditions",
             "Live charts from 1 minute to 1 day with VWAP, RSI and moving averages",
             "Price and straddle alerts in the app, on Telegram and by email",
         ]}]},
        {"h2": "What does it cost?",
         "answer": "Monthly is ₹1,999 a month plus 18% GST, which is ₹2,358.82. The 12-month plan is ₹1,500 a month before "
                   "GST, paid once as ₹21,240 with GST. Both include every tool. Online payment opens soon, and partner "
                   "academy coupons can be used after you sign up.",
         "blocks": [PRICE_TABLE]},
        {"h2": "Is Samatryx Terminal trading advice?",
         "answer": "No. Samatryx Terminal describes the market with timed data and plain words. It never gives buy or sell "
                   "recommendations, entries, targets or stop-losses, and it is not registered with SEBI as an adviser. SEBI's "
                   "studies found about nine in ten individual F&O traders lost money, so we keep risk in view.",
         "blocks": []},
        {"h2": "How do you start?",
         "answer": "Create your account with your name, email, mobile and what you trade. Confirm your email with the six-digit "
                   "code we send. Then choose a plan when payment opens, or enter a coupon if you have one. Questions first? "
                   "Leave your details below or WhatsApp us.",
         "blocks": [{"type": "steps", "items": [
             "Create your account.",
             "Confirm your email with the six-digit code.",
             "Choose a plan or enter your coupon.",
             "Open the terminal on the web or your phone.",
         ]}]},
    ],
    "faqs": [
        {"q": "Does it work on my phone?",
         "a": "Yes. Open Samatryx in your phone's browser and add it to your home screen. The option chain, index cards and "
              "market lights are sized for a phone, and your watchlists, settings and alerts follow you between phone and "
              "computer. An account signs in on one device at a time."},
        {"q": "What do I see when the market is closed?",
         "a": "Every screen keeps the last values it received: the last price where the market closed, the last candles and "
              "the last open interest, each with its time. You never see 0 or an empty screen after hours, at weekends or on "
              "holidays. Live updates start again at the next open."},
    ],
    "related": [],
    "sources": [SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": True,
}

CHECKLIST = {
    "path": "/free/expiry-day-checklist/",
    "kind": "landing",
    "nav": "Expiry-day checklist",
    "title": "Expiry-day checklist for option traders",
    "description": "A free, printable expiry-day checklist for index option traders: contracts and timings, straddle price, "
                   "open interest, your own loss limit and the diary.",
    "intent": "informational",
    "h1": "Expiry-day checklist for index option traders",
    "lead": "A printable list for expiry days: know the contract and its timings, read the straddle price and open interest, "
            "write your own loss limit, and review the day. It covers what to check, never what to trade.",
    "proof": ["Session times checked against NSE circulars, Dec 2026",
              "Eight stages, from the night before to the diary",
              "For learning: no entries, targets or stop-losses"],
    "cta": SIGNUP,
    "summary": "This free checklist is for people in India who trade or study NIFTY, BANKNIFTY and SENSEX options. It lists "
               "what to check on expiry day: which contract expires, the session times, the straddle price, open interest, "
               "your own limits and the diary. It is educational and gives no trade instructions.",
    "sections": [
        {"h2": "Which contracts expire, and when?",
         "answer": "NIFTY weekly options expire on Tuesday and SENSEX weekly options on Thursday. BANKNIFTY, FINNIFTY and "
                   "MIDCPNIFTY have monthly contracts only, expiring on the last Tuesday of the month. When an expiry day is a "
                   "holiday, the contract expires on the trading day before it.",
         "blocks": [
             {"type": "table", "head": ["Index", "Weekly expiry", "Monthly expiry"], "rows": [
                 ["NIFTY", "Tuesday", "Last Tuesday of the month"],
                 ["SENSEX", "Thursday", "Last Thursday of the month"],
                 ["BANKNIFTY", "None", "Last Tuesday of the month"],
                 ["FINNIFTY, MIDCPNIFTY", "None", "Last Tuesday of the month"],
             ]},
             {"type": "table", "head": ["Date", "What expires (contract list of 21 Dec 2026)"], "rows": [
                 ["Tue 22 Dec 2026", "NIFTY weekly"],
                 ["Thu 24 Dec 2026", "SENSEX weekly"],
                 ["Fri 25 Dec 2026", "Christmas: exchanges closed"],
                 ["Tue 29 Dec 2026", "NIFTY, BANKNIFTY, FINNIFTY and MIDCPNIFTY monthly"],
                 ["Thu 31 Dec 2026", "SENSEX monthly"],
                 ["Tue 5 Jan 2027", "NIFTY weekly"],
                 ["Mon 25 Jan 2027", "NIFTY, BANKNIFTY, FINNIFTY and MIDCPNIFTY monthly, a day early because 26 Jan is Republic Day"],
             ]},
         ]},
        {"h2": "What are the timings on expiry day?",
         "answer": "The market opens at 09:15 IST. Contracts expiring that day stop trading at 15:30 IST. From 7 Dec 2026, other "
                   "index and stock F&O contracts trade until 15:45 IST, while the cash market's continuous session ends at "
                   "15:30. Your broker may close expiring positions earlier, so check its cut-off time.",
         "blocks": [{"type": "table", "head": ["Time (IST)", "What happens"], "rows": [
             ["09:15", "Market opens"],
             ["14:45", "Last 45 minutes begin: fast price moves are common"],
             ["15:30", "Expiring contracts stop trading; cash continuous session ends"],
             ["15:30 to 15:40", "Closing auction for F&O stocks in the cash market"],
             ["15:45", "Other index and stock F&O contracts stop trading"],
         ]}]},
        {"h2": "What should you check before the market opens?",
         "answer": "Confirm which contract expires today and that the exchange is open. Note the previous day's high, low and "
                   "close and the day's pivot levels. Write down your loss limit for the day and the most you will risk on one "
                   "trade. Check your broker's margin and its cut-off time for expiring positions.",
         "blocks": [{"type": "steps", "items": [
             "Confirm the expiry and check the exchange holiday list.",
             "Note yesterday's high, low and close, and today's pivot levels.",
             "Write your loss limit for the day and your risk per trade.",
             "Check your broker's margin and its cut-off time for expiring positions.",
             "Note any scheduled news, such as a policy meeting or data release.",
         ]}]},
        {"h2": "How do you read the straddle price at the open?",
         "answer": "The at-the-money straddle is the call plus the put premium at the strike nearest the index. It is a common "
                   "rough guide to the size of move the market is pricing before expiry. On expiry day it usually shrinks fast "
                   "as time value runs out, so note its level at the open.",
         "blocks": [{"type": "steps", "items": [
             "Find the strike nearest the index spot.",
             "Add the call and put premium at that strike.",
             "Note the total and the time, then watch how it changes through the day.",
         ]}, {"type": "note", "text": "A straddle price describes what the market is pricing now. It does not say which way the index will move."}]},
        {"h2": "What should you watch in open interest during the day?",
         "answer": "Look at where the largest call and put open interest sits, and at how it changes, not only the totals. Read "
                   "the put–call ratio with its expiry and time. Open interest describes positions that are open; it does not "
                   "tell you which way the index will move next.",
         "blocks": [{"type": "list", "items": [
             "Strikes with the largest call and put open interest",
             "Change in open interest since the previous close",
             "Put–call ratio for the expiring contract, with its time",
             "Whether price and open interest are moving together or apart",
         ]}]},
        {"h2": "How do you keep to your own limits?",
         "answer": "Write your loss limit and risk per trade before the open, while you are calm. During the day, compare your "
                   "running result with that limit at fixed times. Decide in advance what you will do if the limit is reached. "
                   "The limits are yours; nobody else should set them for you.",
         "blocks": [{"type": "list", "items": [
             "Daily loss limit, written before 09:15 IST",
             "Most you will risk on one trade",
             "Fixed check times, for example 11:00, 13:00 and 14:45 IST",
             "What you will do when a limit is reached",
         ]}]},
        {"h2": "What changes near the close?",
         "answer": "In the last 45 minutes fast price moves are common, and premiums of expiring options can change sharply. "
                   "Expiring contracts stop at 15:30 IST. Index options are cash-settled at the final settlement price set by "
                   "the exchange. Know your broker's own square-off time, which can be earlier.",
         "blocks": []},
        {"h2": "What should you review after the close?",
         "answer": "Write a short diary entry while the day is fresh. Note what you planned, what you did, and whether you kept "
                   "your limits. Look again at the straddle chart and open interest for the day. Over several expiries, the "
                   "diary shows your own habits more clearly than memory does.",
         "blocks": [{"type": "steps", "items": [
             "Write what you planned before the open.",
             "Write what you actually did, with times.",
             "Note whether you kept your loss limit and risk per trade.",
             "Look at the day's straddle chart and open interest changes.",
             "Write one thing to keep and one thing to change.",
         ]}, {"type": "note", "text": "This checklist is for learning. It does not tell you what to buy or sell. Trading in F&O "
                                      "is high risk and losses can be quick."}]},
    ],
    "faqs": [
        {"q": "Can I print this checklist?",
         "a": "Yes. Use your browser's print option to print this page or save it as a PDF. The tables and steps are laid out to "
              "fit on paper. Keep a fresh copy for each expiry day and write your own loss limit and diary notes on it by hand."},
        {"q": "Is this checklist trading advice?",
         "a": "No. The checklist lists things to check and write down on expiry day. It does not suggest any trade, entry, target "
              "or stop-loss. Every decision is yours. If you want advice suited to you, speak to a SEBI-registered investment "
              "adviser."},
        {"q": "When does a NIFTY weekly expiry move to another day?",
         "a": "When the Tuesday expiry falls on an exchange holiday, the contract expires on the trading day before it, usually "
              "the Monday. Check the NSE holiday list for the year before each expiry week. Samatryx Terminal reads expiry "
              "dates from the exchange contract list, so its screens show the date that actually applies."},
        {"q": "How is an index option settled on expiry day?",
         "a": "Index options in India are cash-settled. In-the-money options are settled at the final settlement price the "
              "exchange sets for the index on expiry day, and out-of-the-money options expire worthless. No shares change "
              "hands. Your broker shows the settlement in your account after the exchange's end-of-day process."},
    ],
    "related": ["/guides/market-timings-expiry-days/", "/guides/straddle-price-expected-move/",
                "/guides/open-interest-option-chain/", "/tools/straddle-chart/"],
    "sources": [NSE_HOLIDAYS, SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,   # useful on its own, so search engines may list it (21 Dec 2026)
}

THANK_YOU = {
    "path": "/thank-you/",
    "kind": "landing",
    "nav": "Thank you",
    "title": "Thank you: what happens next",
    "description": "Thanks for your details. We usually reply on WhatsApp or by phone within one working day. Meanwhile, get "
                   "the expiry-day checklist or read a guide.",
    "intent": "navigational",
    "h1": "Thank you. We have your details.",
    "lead": "We usually reply on WhatsApp or by phone within one working day. While you wait, get the expiry-day checklist, "
            "read a short guide, or see what the plans cost.",
    "proof": ["We usually reply within one working day",
              "We never sell your personal details",
              "Questions now? WhatsApp +91 96065 68676"],
    "cta": SIGNUP,
    "summary": "You have sent your details to Samatryx Terminal, a market-data web app for Indian index options. We usually "
               "reply on WhatsApp or by phone within one working day. You can create your account now, or read the free "
               "expiry-day checklist and guides first. Plans cost ₹1,999 a month plus GST.",
    "sections": [
        {"h2": "What happens next?",
         "answer": "A member of the Samatryx Terminal team will reply on WhatsApp or by phone, usually within one working day. "
                   "We answer your questions about the tools, the plans and coupons. If you asked for the checklist, its link "
                   "is below. You can create your account whenever you are ready.",
         "blocks": [{"type": "steps", "items": [
             "We read your details and what you trade.",
             "We reply on WhatsApp or by phone, usually within one working day.",
             "You create your account when you are ready.",
         ]}]},
        {"h2": "What can you read while you wait?",
         "answer": "Start with the expiry-day checklist, a printable list of what to check on expiry days. Then read how to read "
                   "open interest in the option chain, and how the straddle price relates to the expected move. The pricing "
                   "page shows both plans with GST worked out.",
         "blocks": [{"type": "list", "items": [
             "Expiry-day checklist for index option traders",
             "Guide: open interest and the option chain",
             "Guide: straddle price and the expected move",
             "Pricing: Monthly and 12-month plans",
         ]}]},
        {"h2": "How will we use your details?",
         "answer": "We use your details only to reply to you and to send what you asked for. We send the newsletter only if you "
                   "agreed to it, and every email has an unsubscribe link. We do not sell your personal data. Ask us at any "
                   "time to correct or delete it.",
         "blocks": []},
    ],
    "faqs": [],
    "related": ["/free/expiry-day-checklist/", "/guides/open-interest-option-chain/", "/guides/straddle-price-expected-move/",
                "/pricing/"],
    "sources": [],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": True,
}

PAGES = [START, CHECKLIST, THANK_YOU]
