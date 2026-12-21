"""Site pages: pricing, FAQ and about (21 Dec 2026). Facts checked against the code on that date:
plans in backend/migrations/0045_launch_plans.py, refunds and contact in frontend/gui/src/legalText.js, data timings in
backend/sources.py, backend/oi_recorder.py, backend/straddle_recorder.py and backend/last_values.py, alerts in
backend/price_alerts.py, sessions in backend/market_hours.py. Wording describes the market and never gives buy or sell advice.
"""

UPDATED = "2026-12-21"
AUTHOR = "Samatryx Terminal team"
SIGNUP = {"label": "Create your account", "href": "/#signup"}

SEBI_STUDY = {"label": "SEBI press release, 23 Sep 2024: study of individual F&O traders (FY22 to FY24)",
              "url": "https://www.sebi.gov.in/sebi_data/attachdocs/sep-2024/1727086965496.pdf"}
SEBI_2026 = {"label": "SEBI press release PR No. 50/2026: trends in retail F&O trading",
             "url": "https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787236407005.pdf"}
NSE_HOLIDAYS = {"label": "NSE: Exchange holidays", "url": "https://www.nseindia.com/resources/exchange-communication-holidays"}
TRADINGVIEW = {"label": "TradingView: Widgets", "url": "https://www.tradingview.com/widget/"}

PRICE_TABLE = {"type": "table", "head": ["Plan", "Price before GST", "GST at 18%", "You pay"],
               "rows": [["Monthly", "₹1,999 a month", "₹359.82", "₹2,358.82 a month"],
                        ["12 months", "₹18,000 (₹1,500 a month)", "₹3,240", "₹21,240 once for 12 months"]]}

PRICING = {
    "path": "/pricing/",
    "kind": "page",
    "nav": "Pricing",
    "title": "Pricing: Monthly and 12-month plans",
    "description": "Samatryx Terminal costs ₹1,999 a month, or ₹1,500 a month on the 12-month plan, plus 18% GST. "
                   "See what is included, refunds and how to start.",
    "intent": "transactional",
    "h1": "Plans and pricing",
    "lead": "Every plan includes every tool: dashboard, option chain, straddles, scanner, live charts and price alerts. "
            "Pay ₹1,999 a month, or ₹1,500 a month when you take 12 months together. GST at 18% is added when you pay.",
    "proof": ["Every tool in both plans, on the web and phone",
              "Prices shown before GST, with the GST worked out",
              "Cancel any time; access runs to the paid date"],
    "cta": SIGNUP,
    "summary": "Samatryx Terminal is a market-data and analytics web app for traders of Indian index options and futures. "
               "Both plans include every tool. Monthly costs ₹1,999 plus GST, which is ₹2,358.82 a month. The 12-month plan "
               "is ₹1,500 a month, paid once as ₹21,240 with GST. It describes the market and gives no buy or sell advice.",
    "sections": [
        {"h2": "What is included in every plan?",
         "answer": "Both plans open the same terminal with every tool. You get the dashboard and market lights, the option "
                   "chain with open interest, straddle charts, the stock scanner and money flow, live charts with indicators, "
                   "and price alerts. There are no add-ons or locked tools. The 12-month plan only changes how you pay.",
         "blocks": [{"type": "list", "items": [
             "Dashboard, indices and market lights",
             "Option chain, open interest and straddles",
             "Scanner, money flow and index stocks",
             "Live charts with indicators and drawing tools",
             "Price alerts in the app, on Telegram and by email",
             "On the web and in your phone's browser",
         ]}]},
        {"h2": "How much does Samatryx Terminal cost?",
         "answer": "The Monthly plan is ₹1,999 a month before GST, so you pay ₹2,358.82 a month. The 12-month plan is ₹1,500 "
                   "a month before GST, paid once as ₹18,000 plus ₹3,240 GST, which is ₹21,240 for the year. Both plans "
                   "include the same tools. The table shows each amount.",
         "blocks": [PRICE_TABLE],
         "h3": [
             {"h3": "How does GST work on the plans?",
              "answer": "Prices on the plan cards are shown per month and exclude GST. GST at 18% is added when you pay. "
                        "For Monthly that is ₹1,999 plus ₹359.82, so ₹2,358.82. For 12 months it is ₹18,000 plus ₹3,240, so "
                        "₹21,240. Each payment comes with an invoice in your account.",
              "blocks": [{"type": "steps", "items": [
                  "Take the plan price before GST, for example ₹1,999.",
                  "Work out 18% of it: ₹1,999 × 0.18 = ₹359.82.",
                  "Add the two: ₹1,999 + ₹359.82 = ₹2,358.82 a month.",
              ]}]},
             {"h3": "How much does the 12-month plan save?",
              "answer": "Twelve months on the Monthly plan cost ₹23,988 before GST. The 12-month plan costs ₹18,000 before "
                        "GST. That saves ₹5,988 a year before GST, or ₹7,065.84 once GST is added. You also make one payment "
                        "instead of twelve, so there are no monthly renewals to remember.",
              "blocks": [{"type": "table", "head": ["", "Monthly × 12", "12-month plan", "Difference"],
                          "rows": [["Before GST", "₹23,988", "₹18,000", "₹5,988"],
                                   ["With 18% GST", "₹28,305.84", "₹21,240", "₹7,065.84"]]}]},
         ]},
        {"h2": "Can I pay online today?",
         "answer": "Online payment opens soon. Until then the plans page shows the plans but does not take payment. You can "
                   "create your account now, confirm your email with a six-digit code and choose a plan as soon as payment "
                   "opens. If a partner academy gave you a coupon, you can enter it after you sign up.",
         "blocks": [{"type": "steps", "items": [
             "Create your account with your name, email, mobile and what you trade.",
             "Confirm your email with the six-digit code we send.",
             "Choose a plan when payment opens, or enter a coupon if you have one.",
         ]}]},
        {"h2": "How do coupons from partner academies work?",
         "answer": "Some trading academies we work with give their students a coupon. A coupon gives the free access stated "
                   "with it, once per account. It has no cash value and cannot be exchanged. Some coupons ask you to join our "
                   "WhatsApp community. When the free period ends, a paid plan is needed to continue.",
         "blocks": [{"type": "note", "text": "Coupon codes are shared only by the academy or by us directly. We never post codes on this site."}]},
        {"h2": "What is the refund policy?",
         "answer": "Plans are paid in advance and access starts as soon as payment succeeds, so fees are generally not "
                   "refundable, including for an unused part of a period. We do refund a double charge, a plan that was not "
                   "activated and could not be fixed within 3 working days, or a long outage caused by a fault on our side.",
         "blocks": [{"type": "list", "items": [
             "You were charged twice for the same period.",
             "You were charged but your plan was not activated, and we could not fix it within 3 working days.",
             "The service was unavailable for a long period because of a fault on our side.",
         ]}, {"type": "note", "text": "Ask within 7 days of the payment with your registered email and invoice number. Approved "
                                      "refunds go to the original payment method, usually within 7 to 10 working days. GST already "
                                      "paid to the government is refunded only as the GST rules allow."}],
         "h3": [
             {"h3": "How do I cancel a plan?",
              "answer": "Open Settings, then Plans, and cancel at any time. Cancelling stops the next renewal and no further "
                        "amount is charged. Your access continues until the end of the period you have already paid for. "
                        "After that date you can still sign in, but only the plans and account pages open.",
              "blocks": []},
         ]},
        {"h2": "Does a plan renew by itself?",
         "answer": "Yes. Unless you cancel, a plan renews at the end of each period at the price then in force. We email a "
                   "reminder in the 3 days before the renewal date. If a renewal payment fails, your access still runs to the "
                   "paid date, so you have time to pay again or cancel.",
         "blocks": []},
        {"h2": "Can one plan be used on my phone and computer?",
         "answer": "Yes. One plan covers the web and your phone's browser, and you can add Samatryx to your home screen. Your "
                   "watchlists, settings and alerts follow you between devices. An account is for one person and signs in on "
                   "one device at a time, so please do not share your login.",
         "blocks": []},
    ],
    "faqs": [
        {"q": "Do the prices include GST?",
         "a": "No. Prices on the plan cards are per month and exclude GST. GST at 18% is added when you pay. Monthly comes to "
              "₹2,358.82 a month. The 12-month plan comes to ₹21,240 paid once, which works out to ₹1,770 a month including "
              "GST. Your invoice shows the amount you paid."},
        {"q": "Is there a free trial?",
         "a": "There is no open free trial at the moment. Students of partner academies may receive a coupon that gives free "
              "access for the period stated with it, once per account. Anyone can create an account, look around the plans "
              "page and choose a plan when online payment opens."},
        {"q": "Do plans include tips or trade recommendations?",
         "a": "No. Samatryx Terminal is a market-data and analytics tool. It shows prices, open interest, straddles and levels, "
              "and describes the market in plain words. It never tells you what to buy or sell. We are not registered with "
              "SEBI as an investment adviser or research analyst."},
        {"q": "What happens when my plan ends?",
         "a": "When the paid period ends without a renewal, your account stays open and you can still sign in. Only the plans "
              "and account pages open until a new payment is made. Your watchlists, settings and alerts are kept, so "
              "everything is where you left it when you pay again."},
        {"q": "Can I get an invoice for my payment?",
         "a": "Yes. Every payment creates an invoice in your account, with an invoice number, the plan, the amount and the "
              "period it covers. You can open your invoices from the plans page in Settings. Keep the invoice number handy if "
              "you ever need to ask us about a payment."},
        {"q": "Can I share one plan with a friend?",
         "a": "No. One account is for one person, and an account signs in on one device at a time. Sharing a login or selling "
              "access breaks our terms and can lead to the account being suspended. Each person who wants to use Samatryx "
              "Terminal needs their own account and plan."},
    ],
    "related": ["/tools/dashboard/", "/tools/option-chain/", "/faq/", "/compare/best-option-analytics-tool/"],
    "sources": [],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}

FAQ = {
    "path": "/faq/",
    "kind": "page",
    "nav": "FAQ",
    "title": "Samatryx Terminal: questions answered",
    "description": "Answers about Samatryx Terminal: what it is, who it is for, price, where the data comes from, closed-market "
                   "screens, phone use, alerts, privacy and refunds.",
    "intent": "informational",
    "h1": "Frequently asked questions",
    "lead": "Short, direct answers about Samatryx Terminal: what it shows, what it costs, how the data works, and how to reach "
            "us. If your question is not here, WhatsApp us on +91 96065 68676.",
    "proof": ["Answers checked against the product on 21 Dec 2026",
              "Prices shown with and without GST",
              "Describes the market; never buy or sell advice"],
    "cta": SIGNUP,
    "summary": "Samatryx Terminal is a market-data and analytics web app for Indian index markets, for traders who follow "
               "NIFTY, BANKNIFTY and SENSEX options and futures. It costs ₹1,999 a month, or ₹1,500 a month on the 12-month "
               "plan, plus GST. It shows live exchange-feed data and never gives buy or sell advice.",
    "sections": [
        {"h2": "What is Samatryx Terminal and who is it for?",
         "answer": "Samatryx Terminal is a web app that brings NIFTY, BANKNIFTY and SENSEX prices, open interest, straddles, "
                   "money flow and live charts into one screen and describes the market in plain words. It is for adults in "
                   "India who trade or study index options and futures and want clear data, not tips.",
         "blocks": [{"type": "dl", "items": [
             ["Market data tool", "Shows prices, open interest, levels and summaries worked out from exchange data."],
             ["Not a broker", "It cannot place orders and does not read your broker account."],
             ["Not an adviser", "It is not registered with SEBI as an investment adviser or research analyst."],
         ]}]},
        {"h2": "How does the data work?",
         "answer": "Indian prices, open interest and candles come from an exchange feed, streamed live while the market is "
                   "open. Option open interest is recorded every 3 minutes. Global prices come from TradingView widgets. When "
                   "the market is closed, every screen keeps the last values received, with their time, never 0 or a blank.",
         "blocks": [{"type": "table", "head": ["Data", "Source", "How often"], "rows": [
             ["Index and stock prices", "Exchange feed", "Live, as trades happen"],
             ["Option open interest", "Exchange feed", "Every 3 minutes"],
             ["At-the-money straddle", "Exchange feed", "Every minute, three nearest expiries"],
             ["Global prices", "TradingView widgets", "As the widget updates"],
             ["Market closed", "Last values received", "Shown with their time"],
         ]}]},
        {"h2": "What does it cost and how do refunds work?",
         "answer": "Monthly is ₹1,999 plus 18% GST, which is ₹2,358.82 a month. The 12-month plan is ₹1,500 a month, paid once "
                   "as ₹21,240 with GST. Fees are generally not refundable, except for a double charge, a plan that was not "
                   "activated, or a long outage on our side. You can cancel any time.",
         "blocks": [PRICE_TABLE]},
        {"h2": "How do I get help?",
         "answer": "Phone or WhatsApp us on +91 96065 68676, or join the Samatryx WhatsApp community for updates and help. "
                   "Include your registered email or mobile number. We acknowledge a complaint within 2 working days and aim "
                   "to resolve it within 15 working days, telling you if we need longer.",
         "blocks": []},
    ],
    "faqs": [
        {"q": "What is Samatryx Terminal?",
         "a": "Samatryx Terminal is a market-data and analytics web app for Indian markets. It shows NIFTY, BANKNIFTY and "
              "SENSEX prices, the option chain with open interest, straddle prices, a stock scanner, money flow, live charts "
              "and price alerts on one screen, and it describes what the market is doing in plain words."},
        {"q": "Who is Samatryx Terminal for?",
         "a": "It is for adults in India who trade or are learning to trade index options and futures, and who want clear, "
              "timed data rather than tips. The scanner and charts also suit people who follow index stocks. "
              "You must be 18 or older to create an account."},
        {"q": "Does Samatryx Terminal give buy or sell advice?",
         "a": "No. Samatryx Terminal describes the market: prices, open interest, levels and plain-words summaries. It never "
              "gives buy or sell recommendations, entries, targets or stop-losses. It is not registered with SEBI as an investment "
              "adviser or research analyst. Every trading decision you make is your own."},
        {"q": "How much does Samatryx Terminal cost?",
         "a": "The Monthly plan is ₹1,999 a month plus 18% GST, so ₹2,358.82 a month. The 12-month plan is ₹1,500 a month "
              "before GST, paid once as ₹21,240 with GST. Both include every tool. Online payment opens soon, and partner "
              "academy coupons can be used after sign-up."},
        {"q": "Where does the data come from?",
         "a": "Indian prices, open interest and candles come from an exchange feed through our market-data provider. Global "
              "prices and the Dow futures chart are TradingView widgets loaded in your browser. Index member lists and the "
              "F&O ban list come from NSE's published files. News headlines come from publishers' public feeds."},
        {"q": "How often does the data update?",
         "a": "Live prices update as trades happen while the market is open. Option open interest is recorded every 3 minutes. "
              "The at-the-money straddle of each option index is recorded every minute for its three nearest expiries. Every "
              "screen shows the time of its data, so you always know how fresh it is."},
        {"q": "What do screens show when the market is closed?",
         "a": "Every screen keeps the last values it received: the last price where the market closed, the last candles and "
              "the last open interest, each with its time. You never see 0 or an empty screen after hours, at weekends or on "
              "exchange holidays. Live updates start again at the next open."},
        {"q": "What are the market hours?",
         "a": "NSE and BSE cash markets trade from 09:15 to 15:30 IST on trading days. From 7 Dec 2026, index and stock "
              "futures and options trade until 15:45 IST, except contracts expiring that day, which stop at 15:30. Samatryx "
              "shows the session phase on every screen, including holidays."},
        {"q": "Can the data be late or wrong?",
         "a": "Yes, sometimes. Data comes from exchanges and suppliers through third parties, and a feed can be delayed, "
              "incomplete or stop without notice. Every screen shows its data time, and figures that fail basic checks are "
              "marked as not available. Always check prices with your broker before you place an order."},
        {"q": "Can I use Samatryx Terminal on my phone?",
         "a": "Yes. Open Samatryx in your phone's browser and add it to your home screen. Index cards, market lights and the "
              "option chain are sized for a phone. Your watchlists, settings and alerts follow you between phone and "
              "computer. An account signs in on one device at a time."},
        {"q": "How do price alerts work?",
         "a": "You can set three kinds of alert: price crosses yesterday's high or low, price crosses a level you set, or the "
              "at-the-money straddle crosses a level you set. Each alert is sent once per level per day, with the same plain "
              "facts in the app, on Telegram and by email."},
        {"q": "Can Samatryx place orders or see my broker account?",
         "a": "No. Samatryx Terminal cannot place orders for you and does not read your broker account, holdings or funds. It "
              "is a separate tool for looking at the market. You place every order yourself, in your own broker's app, after "
              "checking the price there."},
        {"q": "Do you sell my personal data?",
         "a": "No. We do not sell your personal data. Analytics and advertising cookies load only if you accept them, and you "
              "can change that choice at any time. Your account and settings are kept on secure servers in India. You can "
              "download your data or delete your account from Settings."},
        {"q": "Can I get a refund?",
         "a": "Fees are paid in advance and are generally not refundable, including for an unused part of a period. We refund "
              "a double charge, a plan that was not activated and could not be fixed within 3 working days, or a long outage "
              "caused by our fault. Ask within 7 days of payment."},
        {"q": "How do I cancel my plan?",
         "a": "Open Settings, then Plans, and cancel at any time. Cancelling stops the next renewal, and no further amount is "
              "charged. You keep access until the end of the period you already paid for. After that you can still sign in, "
              "but only the plans and account pages open."},
        {"q": "Can I use a coupon?",
         "a": "Yes, if you have one. Some partner academies give their students a coupon for a stated period of free access. "
              "You enter it after you sign up and confirm your email. A coupon works once per account, has no cash value and "
              "may ask you to join our WhatsApp community."},
        {"q": "Which markets does Samatryx Terminal cover?",
         "a": "The main screens cover NIFTY, BANKNIFTY and SENSEX. Option open interest is also recorded for FINNIFTY, "
              "MIDCPNIFTY and BANKEX. Stock pages cover NIFTY 500 shares and every F&O stock, with their sectors. Global "
              "indices and the Dow futures chart appear through TradingView widgets."},
        {"q": "How do I contact Samatryx?",
         "a": "Phone or WhatsApp us on +91 96065 68676. Please include your registered email or mobile number, and the invoice "
              "number for a payment question. You can also join the Samatryx WhatsApp community for product updates, new "
              "features and help from the team."},
    ],
    "related": ["/pricing/", "/about/", "/tools/option-chain/", "/tools/price-alerts/", "/guides/market-timings-expiry-days/"],
    "sources": [NSE_HOLIDAYS, TRADINGVIEW],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}

ABOUT = {
    "path": "/about/",
    "kind": "page",
    "nav": "About",
    "title": "About Samatryx Terminal",
    "description": "Who makes Samatryx Terminal, what it does, who it is for, what it costs, how its exchange-feed data is "
                   "produced, and the wording rules every page follows.",
    "intent": "navigational",
    "h1": "About Samatryx Terminal",
    "lead": "Samatryx Terminal is an Indian market-data and analytics web app. It shows index prices, open interest, straddles "
            "and live charts on one calm screen, and describes the market in plain words. It never tells anyone what to buy "
            "or sell.",
    "proof": ["Built and run in India by the Samatryx Terminal team",
              "Every screen shows the time of its data",
              "No tips, calls, targets or stop-loss suggestions"],
    "cta": SIGNUP,
    "summary": "Samatryx Terminal is made by the Samatryx Terminal team in India for traders of NIFTY, BANKNIFTY and SENSEX "
               "options and futures. It turns exchange-feed data into option chains, straddle charts, scanners and alerts. "
               "It costs ₹1,999 a month, or ₹1,500 a month on the 12-month plan, plus GST.",
    "sections": [
        {"h2": "Who are we?",
         "answer": "We are the Samatryx Terminal team, based in India. We build and run Samatryx Terminal, a market-data and "
                   "analytics web app for Indian index markets. We are not a stockbroker, and we are not registered with SEBI "
                   "as an investment adviser or research analyst. We make tools that describe the market.",
         "blocks": []},
        {"h2": "What does Samatryx Terminal do?",
         "answer": "It collects live exchange data and shows it the same way on every page. You see index prices and futures, "
                   "the option chain with open interest, straddle prices, a 13-check stock scanner, money flow by sector, live "
                   "charts with indicators, and price alerts. Market lights sum up conditions in plain words.",
         "blocks": [{"type": "list", "items": [
             "Dashboard: market mood, global cues and sector heatmaps.",
             "Indices: NIFTY, BANKNIFTY and SENSEX with spot, futures, daily levels and a market light.",
             "Options: open interest by strike and the put–call ratio for one expiry.",
             "Straddles: a strike's call plus put premium through the day.",
             "Scanner: stocks where most of 13 checks point the same way.",
             "Charts: candles from 1 minute to 1 day with moving averages, Bollinger Bands, RSI and VWAP.",
             "Alerts: plain-fact price and straddle alerts in the app, on Telegram and by email.",
         ]}]},
        {"h2": "Who is Samatryx Terminal for?",
         "answer": "It is for adults in India who trade or study index options and futures, mainly NIFTY, BANKNIFTY and SENSEX. "
                   "It suits people who want timed, labelled data and plain descriptions instead of tips. It also suits trading "
                   "academy students who want to see lessons on a live screen.",
         "blocks": []},
        {"h2": "What does it cost?",
         "answer": "There are two plans with the same tools. Monthly is ₹1,999 a month before GST, or ₹2,358.82 with 18% GST. "
                   "The 12-month plan is ₹1,500 a month before GST, paid once as ₹21,240 with GST. Online payment opens soon; "
                   "partner academy coupons work after sign-up.",
         "blocks": [PRICE_TABLE]},
        {"h2": "How is the data produced?",
         "answer": "Indian prices, open interest and candles come from an exchange feed and stream live while the market is "
                   "open. Option open interest is saved every 3 minutes and the at-the-money straddle every minute. Global "
                   "prices are TradingView widgets. Outside market hours, screens keep the last values received, with their time.",
         "blocks": [{"type": "dl", "items": [
             ["Live prices", "Exchange feed, updated as trades happen."],
             ["Option open interest", "Recorded every 3 minutes for NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX and BANKEX."],
             ["Straddles", "The at-the-money straddle of each option index, every minute, for its three nearest expiries."],
             ["Daily levels", "Standard pivot formulas on the previous trading day's high, low and close, shown only when the data passes checks."],
             ["Put–call ratio", "Total put open interest divided by total call open interest for one expiry, always with its expiry and time."],
             ["Global prices", "TradingView widgets loaded in your browser."],
             ["Index members and ban list", "NSE's published files."],
             ["Closed market", "The last price where the market closed, the last candles and the last open interest, with their time."],
         ]}]},
        {"h2": "What are our wording rules?",
         "answer": "Every screen, alert and page describes the market and never gives advice. We do not write buy or sell recommendations, "
                   "entries, targets, stop-losses or promises of returns. Alerts state plain facts with a price and a time. We "
                   "show the SEBI finding that about nine in ten individual F&O traders lost money.",
         "blocks": [{"type": "list", "items": [
             "Describe what the market is doing; never say what to do.",
             "Label spot as the index and futures as futures, each with its time.",
             "Mark a figure as being checked or not available when the data looks wrong.",
             "You always type your own stop in My Trading; nothing is suggested.",
             "Keep the risk notice in view: trading in F&O can lose money quickly.",
         ]}]},
        {"h2": "How are these pages kept up to date?",
         "answer": "Every page is written by the Samatryx Terminal team and shows its last-updated date. We check each page "
                   "against the product when a feature, price or market timing changes. The exchange holiday list is updated "
                   "each December when the next year's circulars are published.",
         "blocks": [{"type": "dl", "items": [
             ["Author", "Samatryx Terminal team"],
             ["Last updated", "21 Dec 2026"],
             ["Prices checked", "21 Dec 2026: ₹1,999 a month, or ₹1,500 a month for 12 months, plus GST"],
         ]}]},
        {"h2": "How can you contact us?",
         "answer": "Phone or WhatsApp us on +91 96065 68676. Include your registered email or mobile number, and the invoice "
                   "number for a payment question. You can also join the Samatryx WhatsApp community at "
                   "chat.whatsapp.com/Bwmyk1jddPi7ol6tDvRueY for updates, new features and help.",
         "blocks": [{"type": "list", "items": [
             "Phone and WhatsApp: +91 96065 68676",
             "WhatsApp community: https://chat.whatsapp.com/Bwmyk1jddPi7ol6tDvRueY",
             "Website: samatryx.trade",
             "Complaints: acknowledged within 2 working days, resolved within 15 working days where possible",
         ]}]},
    ],
    "faqs": [
        {"q": "Is Samatryx Terminal registered with SEBI?",
         "a": "No. Samatryx Terminal is a market-data and analytics tool, not a stockbroker, investment adviser or research "
              "analyst, so it does not need to give, and does not give, investment advice. If you want advice suited to you, "
              "please speak to a SEBI-registered investment adviser."},
        {"q": "Why does Samatryx not give tips?",
         "a": "Tips tell people what to do, and that is advice. Samatryx is built to show what the market is doing, clearly and "
              "with timestamps, so you can make your own decisions. SEBI's studies found that about nine in ten individual F&O "
              "traders lost money, so we keep risk in plain view."},
        {"q": "Where is my data stored?",
         "a": "Your account details, settings and alerts are stored on secure servers in India. Passwords are kept only as a "
              "one-way hash. We do not sell your data, and analytics cookies load only if you accept them. You can download "
              "your data or delete your account from Settings at any time."},
        {"q": "Which broker does Samatryx use?",
         "a": "Samatryx does not connect to your broker. Indian market data reaches us as an exchange feed through a market-data "
              "provider, and every screen labels its source as the exchange feed with its time. You place orders yourself in "
              "your own broker's app."},
    ],
    "related": ["/pricing/", "/faq/", "/tools/dashboard/", "/guides/open-interest-option-chain/", "/compare/best-option-analytics-tool/"],
    "sources": [SEBI_STUDY, SEBI_2026, TRADINGVIEW, NSE_HOLIDAYS],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}

PAGES = [PRICING, FAQ, ABOUT]
