"""Comparison pages (21 Dec 2026): a broker's free option chain as a category against Samatryx Terminal, and a checklist
for choosing an option-analytics tool. No competitor products or brokers are named. Samatryx facts checked against the
code on that date: no order placement or account link anywhere in backend/ or frontend/gui/src, OI and straddle history
kept 14 days (backend/oi_recorder.py, backend/straddle_recorder.py), three alert kinds and 30 rules a user
(backend/price_alerts.py), data badge limits (backend/data_badge.py), payment switched off (backend/plans.py).
"""

UPDATED = "2026-12-21"
AUTHOR = "Samatryx Terminal team"
SIGNUP = {"label": "Create your account", "href": "/#signup"}

SEBI_STUDY = {"label": "SEBI press release, 23 Sep 2024: 93% of individual traders lost money in equity F&O, FY22 to FY24",
              "url": "https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-"
                     "individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-"
                     "crores-over-three-years_86906.html"}
SEBI_EXPIRY = {"label": "SEBI circular, 26 May 2025: Final settlement day (expiry day) for equity derivatives contracts",
               "url": "https://www.sebi.gov.in/legal/circulars/may-2025/final-settlement-day-expiry-day-for-equity-derivatives-"
                      "contracts_94189.html"}
NSE_NIFTY_FO = {"label": "NSE: NIFTY 50 futures and options contract specifications",
                "url": "https://www.nseindia.com/static/products-services/equity-derivatives-nifty50"}

PRICE_TABLE = {"type": "table", "head": ["Plan", "Before GST", "With 18% GST"],
               "rows": [["Monthly", "₹1,999 a month", "₹2,358.82 a month"],
                        ["12 months", "₹18,000 (₹1,500 a month)", "₹21,240 once"]]}


BROKER_CHAIN = {
    "path": "/compare/broker-option-chain-vs-samatryx/",
    "kind": "compare",
    "nav": "Broker chain vs Samatryx",
    "title": "Broker option chain vs Samatryx",
    "description": "An honest comparison of a broker's free built-in option chain and Samatryx Terminal: what each does "
                   "well, a feature table, and when the free chain is enough.",
    "intent": "commercial",
    "h1": "A broker's free option chain vs Samatryx Terminal: an honest look",
    "lead": "If you trade options, your broker's app likely includes a free option chain. This page compares that kind of "
            "chain with Samatryx Terminal, says when the free one is enough, and lists what Samatryx Terminal does not do.",
    "proof": ["OI recorded every 3 minutes; history kept 14 days",
              "Straddles recorded every minute for six indices",
              "No order placement and no buy or sell advice"],
    "cta": SIGNUP,
    "summary": "This page is for index option traders deciding whether a broker's free option chain is enough. It compares "
               "the two honestly, feature by feature. Samatryx Terminal adds recorded OI history, three PCRs, "
               "minute-by-minute straddles, alerts and data badges for ₹1,999 a month plus GST, but places no orders and "
               "gives no buy or sell advice.",
    "sections": [
        {"h2": "What does a broker's free option chain do well?",
         "answer": "A broker's built-in chain is free with your trading account and sits next to your orders. It usually "
                   "shows live prices, open interest, OI change and often implied volatility and Greeks. Many let you place "
                   "an order straight from a strike. For a quick look before a trade, that convenience is hard to beat.",
         "blocks": [{"type": "list", "items": [
             "No extra cost beyond your trading account",
             "Orders, positions and margin in the same app",
             "Live prices and open interest for every listed strike",
             "Often a payoff chart or basket order tool",
         ]}]},
        {"h2": "What does Samatryx Terminal add to the option chain?",
         "answer": "Samatryx Terminal records the chain every three minutes, so you can see how open interest built up "
                   "through the day, not just the latest figure. It shows three PCRs with their time, records ATM "
                   "straddles every minute, adds max pain, build-up labels and OI change windows, and marks every card "
                   "Live, Late, Stopped or Closed.",
         "blocks": [{"type": "list", "items": [
             "OI trend through the day for the two nearest expiries",
             "OI change over 3, 6, 15 or 30 minutes, or 1 hour",
             "PCR (all strikes), PCR (ATM ±2) and PCR (change in OI)",
             "ATM straddle and strangles every minute, three expiries, six indices",
             "Alerts in the app, on Telegram and by email",
             "Last values with their time when the market is closed",
         ]}]},
        {"h2": "How do they compare feature by feature?",
         "answer": "The table compares a typical free broker chain with Samatryx Terminal on 21 Dec 2026. Broker features "
                   "vary, so check your own app. The short version: the broker chain wins on cost and order placement; "
                   "Samatryx Terminal wins on recorded history, straddle tracking and data-freshness labels.",
         "blocks": [{"type": "table", "head": ["Feature", "Typical free broker chain", "Samatryx Terminal"],
                     "rows": [["Cost", "Free with a trading account", "₹1,999 a month, or ₹1,500 a month on 12 months, plus GST"],
                              ["Place orders", "Yes, usually from the chain", "No"],
                              ["Live OI and OI change", "Yes", "Yes, against the previous session's close"],
                              ["OI history through the day", "Varies", "Recorded every 3 minutes, kept 14 days"],
                              ["Short OI change windows", "Varies", "3, 6, 15 or 30 minutes, or 1 hour"],
                              ["Put–call ratio", "Varies", "Three PCRs, each with its expiry and time"],
                              ["ATM straddle chart", "Varies", "Every minute, six indices, three expiries"],
                              ["Max pain, IV and delta", "Varies", "Shown with the chain"],
                              ["Data freshness label", "Varies", "Live, Late, Stopped or Closed on every card"],
                              ["Market closed", "Varies", "Last values with their time, never 0"],
                              ["Alerts", "Varies", "Yesterday's high or low, your price levels, straddle levels"],
                              ["Buy or sell advice", "Varies", "None"]]}]},
        {"h2": "When is the broker's free chain enough?",
         "answer": "The free chain is enough if you mainly need a live snapshot before placing an order. That fits traders "
                   "who check a few strikes, hold positions for days, or trade rarely. If you do not look back at how OI "
                   "built up, track straddles or need alerts outside your broker, paying for another tool adds little.",
         "blocks": [{"type": "list", "items": [
             "You check the chain a few times a day",
             "You only need the current OI, not how it changed",
             "You do not follow straddle prices through the session",
             "You prefer one app for analysis and orders",
         ]}]},
        {"h2": "When does Samatryx Terminal help?",
         "answer": "It helps when you follow index options through the session and want the record, not just the snapshot. "
                   "Examples: comparing OI at 10:00 with OI at 14:00, watching the ATM straddle decay on expiry day, "
                   "reading three PCRs with their time, or getting a Telegram alert when NIFTY crosses yesterday's high.",
         "blocks": [{"type": "list", "items": [
             "Weekly expiry traders of NIFTY and SENSEX",
             "Traders who track straddles and strangles through the day",
             "Learners who want plain labels such as Between S1 and R1",
             "Anyone who wants to know how fresh each number is",
         ]}]},
        {"h2": "What does Samatryx Terminal not do?",
         "answer": "Samatryx Terminal places no orders and does not connect to your trading account. It gives no buy or "
                   "sell advice, entries, targets or stop-losses. It covers Indian markets only: NSE and BSE indices and "
                   "stocks, plus a few MCX commodity futures. It has no backtesting and no separate phone app; it runs in "
                   "your phone's browser.",
         "blocks": [{"type": "list", "items": [
             "No order placement and no trading account link",
             "No buy or sell advice, entries, targets or stop-losses",
             "Indian markets only; overseas quotes appear for reference only",
             "Recorded OI and straddle history kept for 14 days",
             "No strategy backtesting",
             "No native app; it works in the phone browser",
             "Online payment is not open yet",
         ]}]},
        {"h2": "How much does Samatryx Terminal cost?",
         "answer": "The Monthly plan is ₹1,999 a month plus 18% GST. The 12-month plan works out to ₹1,500 a month: "
                   "₹18,000 plus GST, which is ₹21,240 in one payment. Both plans include every tool. Online payment is "
                   "not open yet, so you can create your account now and choose a plan when payment opens.",
         "blocks": [PRICE_TABLE]},
    ],
    "faqs": [
        {"q": "Can I place orders from Samatryx Terminal?",
         "a": "No. Samatryx Terminal is for reading the market, not for trading. It does not connect to your trading "
              "account and has no order buttons. You keep placing orders in your broker's app as you do today. You can keep "
              "both open: the terminal for analysis and the broker app for orders."},
        {"q": "Do I need to change my broker to use Samatryx Terminal?",
         "a": "No. Samatryx Terminal works on its own with an email sign-up and does not ask for your broker login. It "
              "works alongside any broker, because it only shows market data and analysis. Your trading account, holdings "
              "and orders stay where they are, and nothing in the terminal can touch them."},
        {"q": "Will the prices match my broker's chain exactly?",
         "a": "They should be very close, because both come from exchange data, but small timing gaps happen. A screen "
              "refreshed a few seconds apart can show different last prices. Samatryx Terminal shows the time of each "
              "update and a Live, Late, Stopped or Closed badge, so you always know how fresh a number is."},
        {"q": "Does Samatryx Terminal work on my phone?",
         "a": "Yes, in your phone's browser. There is no separate app to install. The option chain, straddle chart, "
              "dashboard and alerts work on the web and on mobile. Alerts can also reach you on Telegram and by email, so "
              "you do not need the terminal open to know a level was crossed."},
        {"q": "Does Samatryx Terminal give trading advice?",
         "a": "No. It describes the market: open interest, put–call ratios, straddles, levels, breadth and data freshness, "
              "each with its time. It gives no buy or sell advice, entries, targets or stop-losses. SEBI found that 93% of "
              "individual F&O traders lost money between FY22 and FY24, so decisions stay with you."},
    ],
    "related": ["/guides/open-interest-option-chain/", "/tools/option-chain/", "/tools/straddle-chart/", "/pricing/",
                "/compare/best-option-analytics-tool/"],
    "sources": [SEBI_STUDY, NSE_NIFTY_FO],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


BEST_TOOL = {
    "path": "/compare/best-option-analytics-tool/",
    "kind": "compare",
    "nav": "Best option analytics",
    "title": "Best option analytics tool: a checklist",
    "description": "What weekly expiry traders should look for in an option-analytics tool, a checklist scoring Samatryx "
                   "Terminal honestly, and the best option for each need.",
    "intent": "commercial",
    "h1": "Best option-analytics tool for weekly expiry traders: what to look for",
    "lead": "Weekly expiry traders need fresh data, recorded history and clear labels more than flashy screens. This page "
            "gives a checklist, scores Samatryx Terminal honestly against it, and names the best kind of tool for each need.",
    "proof": ["Data badge with update time on every card",
              "Recorded OI and straddle history for 14 days",
              "Scored honestly, including where it falls short"],
    "cta": SIGNUP,
    "summary": "This page is for NIFTY and SENSEX weekly expiry traders choosing an option-analytics tool. It sets out ten "
               "criteria, scores Samatryx Terminal against each, including where it falls short, and suggests the best kind "
               "of tool for learning, fast reads, phone alerts and order placement. Samatryx Terminal costs ₹1,999 a month "
               "plus GST.",
    "sections": [
        {"h2": "What should a weekly expiry trader look for in an option-analytics tool?",
         "answer": "Look for data you can trust and read fast. That means a visible update time on every number, open "
                   "interest recorded through the day, clear put–call ratios, a straddle chart for the expiry, alerts that "
                   "reach your phone, and honest labels. Price and what the tool will not do matter as much.",
         "blocks": [{"type": "list", "items": [
             "Data freshness: an update time and status on every number",
             "Intraday OI history, not just the latest figure",
             "Put–call ratios that name the expiry and the time",
             "ATM straddle tracking through the session",
             "Alerts that reach your phone",
             "Honest behaviour when the market is closed",
             "Plain labels you can learn from",
             "Coverage of the indices you trade",
             "Order placement, if you want it in the same tool",
             "A clear price with GST shown",
         ]}]},
        {"h2": "How does Samatryx Terminal score against each criterion?",
         "answer": "Samatryx Terminal is strong on data freshness, intraday OI history, PCRs, straddles and closed-market "
                   "behaviour. It is partial on alerts, which cover three kinds, and on coverage, which is Indian markets "
                   "only. It does not offer order placement or backtesting. The table gives each score and the reason, as "
                   "checked on 21 Dec 2026.",
         "blocks": [{"type": "table", "head": ["Criterion", "Samatryx Terminal today", "Score"],
                     "rows": [["Data freshness", "Live, Late, Stopped or Closed badge with the update time on every card", "Strong"],
                              ["Intraday OI history", "Recorded every 3 minutes for the two nearest expiries; kept 14 days", "Strong"],
                              ["Put–call ratios", "Three PCRs, each with its expiry and time", "Strong"],
                              ["Straddle tracking", "ATM straddle and strangles every minute; six indices, three expiries", "Strong"],
                              ["Alerts on your phone", "App, Telegram and email; three alert kinds, up to 30 rules", "Partial"],
                              ["Market closed", "Last values with their time, never 0 or a blank screen", "Strong"],
                              ["Learning", "Plain labels such as Between S1 and R1, and a five-step first-time guide", "Good"],
                              ["Coverage", "NSE and BSE indices and stocks, a few MCX futures; no overseas or crypto analysis", "Partial"],
                              ["Order placement", "Not offered", "Not offered"],
                              ["Price", "₹1,999 a month, or ₹1,500 a month on 12 months, plus GST; payment not open yet", "Clear"]]},
                    {"type": "note", "text": "Scores are our own reading of the product against this checklist. Check any "
                                             "tool, including this one, against your own needs."}]},
        {"h2": "Which tool is best for learning options?",
         "answer": "For learning, pick a tool that explains what it shows instead of telling you what to trade. Look for "
                   "plain labels, worked numbers and the time on every figure. Samatryx Terminal uses labels such as "
                   "Between S1 and R1 and Short covering, and its guides work each formula by hand.",
         "blocks": [{"type": "list", "items": [
             "Exchange contract pages, such as NSE's, explain the rules for free",
             "A broker's free chain is enough to practise reading OI",
             "Samatryx Terminal adds labelled build-up, three PCRs and worked guides",
         ]}]},
        {"h2": "Which tool is best for fast intraday reads?",
         "answer": "For fast reads, you want one screen that sums up the market and tells you how fresh it is. Samatryx "
                   "Terminal's Dashboard shows Market mood from breadth, India VIX, PCR and sector money, and each index "
                   "card has a light reading Signals mostly agree, Mixed signals or High-risk conditions, with a data badge.",
         "blocks": [{"type": "list", "items": [
             "Dashboard: Market mood, global cues and sector heatmaps",
             "Scanner: 13 checks a stock, shown as dots with a count such as 12 of 13 checks up",
             "Data badge: Live, Late, Stopped or Closed, with the update time",
         ]}]},
        {"h2": "Which tool is best for alerts on your phone?",
         "answer": "Choose a tool whose alerts reach you where you already look and state plain facts. Samatryx Terminal "
                   "sends the same message in the app, on Telegram and by email, once per level per day, for three kinds: "
                   "yesterday's high or low, a price level you set, and an ATM straddle level you set.",
         "blocks": [{"type": "p", "text": "Example message: NIFTY spot crossed yesterday's high of 26,100. Price 26,104 at "
                                          "10:42 IST."},
                    {"type": "note", "text": "Alerts cover NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX. If you need "
                                             "alerts on single stocks or custom indicators, look at other tools."}]},
        {"h2": "What if you need order placement?",
         "answer": "Then look elsewhere. Samatryx Terminal does not place orders or connect to a trading account, by design. "
                   "Your broker's own platform, with its built-in option chain, is the right place for orders. Some traders "
                   "pair a broker app for orders with a separate analytics tool for reading the market."},
        {"h2": "Which tool is best for expiry-day straddle tracking?",
         "answer": "On expiry day, premiums change by the minute, so you want minute-level records and the strike choice "
                   "explained. Samatryx Terminal records the ATM straddle every minute, picks ATM from the synthetic "
                   "future, shows ATM shifts, VWAP and strangles, and follows the 15:30 close of expiring index contracts."},
        {"h2": "How do you test a tool before paying?",
         "answer": "Use it through one full session and one expiry day. Check the update time on every number, compare a "
                   "few strikes with your broker's chain, look at the screen after the close, and try an alert. If a tool "
                   "hides its timing or tells you what to trade, treat that as a warning sign.",
         "blocks": [{"type": "steps", "items": [
             "Open the tool at 09:15 and note how quickly the first numbers update.",
             "Compare five strikes of OI with your broker's chain at the same minute.",
             "Watch the ATM straddle through the last hour of an expiry day.",
             "Set one alert and check that it arrives on your phone.",
             "Open the tool after 15:45 and on a holiday: it should show the last values with their time.",
         ]}]},
    ],
    "faqs": [
        {"q": "Is there one best option-analytics tool for everyone?",
         "a": "No. A trader who checks the chain twice a day before placing an order is well served by a broker's free "
              "chain. A trader who follows straddles and open interest all session, or wants phone alerts on levels, needs "
              "recorded history and freshness labels. Match the tool to how you actually trade."},
        {"q": "Why does data freshness matter on expiry day?",
         "a": "On expiry day an ATM option can lose a large part of its value within an hour, so a number that is even a "
              "minute old can mislead. A tool should show when each figure was updated. Samatryx Terminal marks a streaming "
              "card Late after 10 seconds and Stopped after 60 seconds without an update."},
        {"q": "Does Samatryx Terminal cover stock options?",
         "a": "Partly. The Options menu has an Equity futures and options page for F&O stocks, with option lists that open "
              "at ATM ±15. The recorded open interest history, the three PCRs and the minute-by-minute straddles cover index "
              "options: NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX, plus BANKEX straddles."},
        {"q": "How much does Samatryx Terminal cost, and can I pay now?",
         "a": "The Monthly plan is ₹1,999 a month and the 12-month plan is ₹1,500 a month, paid as ₹18,000, both plus 18% "
              "GST. The 12-month total with GST is ₹21,240. Online payment is not open yet. You can create your account "
              "today and choose a plan once payment opens."},
    ],
    "related": ["/compare/broker-option-chain-vs-samatryx/", "/guides/open-interest-option-chain/",
                "/guides/straddle-price-expected-move/", "/tools/price-alerts/", "/pricing/"],
    "sources": [SEBI_STUDY, SEBI_EXPIRY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


PAGES = [BROKER_CHAIN, BEST_TOOL]
