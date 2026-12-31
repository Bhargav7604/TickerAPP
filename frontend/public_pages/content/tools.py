"""The seven tool pages (/tools/...): what each Samatryx Terminal tool shows, as questions traders ask, with direct answers.

Every fact here was checked against the code on 21 Dec 2026 (backend/ and frontend/gui/src/components/). Session times
follow backend/market_hours.py: cash 09:15-15:30 IST; index F&O 09:15-15:45 IST from 7 Dec 2026, contracts expiring that
day stop at 15:30. The pages describe the market and the product; they never tell anyone to buy or sell (A5).
"""

UPDATED = "2026-12-21"
AUTHOR = "Samatryx Terminal team"
CTA = {"label": "Create your account", "href": "/#signup"}
PRICE = "Plans cost ₹1,999 a month, or ₹1,500 a month on the 12-month plan, plus GST."
SEBI_STUDY = {
    "label": "SEBI: Profitability of Individual Traders in the Equity Derivatives Segment (FY25–FY26), Aug 2026",
    "url": "https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787233506209.pdf",
}


def cost_answer(tool):
    return (f"{tool} is part of every Samatryx Terminal plan: ₹1,999 a month plus 18% GST, or ₹1,500 a month on the "
            "12-month plan, which is ₹18,000 plus GST charged once. Online payment opens soon. Plans are listed on "
            "the pricing page, and a coupon can be entered after you sign up.")


def phone_answer(tool, detail):
    return (f"Yes. Samatryx runs in your phone's browser, and you can add it to your home screen like an app. {tool} "
            f"{detail} Light and dark themes are available, and your settings follow you to another device after you sign in.")


PAGES = [
    # ------------------------------------------------------------------------------------------------ 1. Dashboard
    {
        "path": "/tools/dashboard/",
        "kind": "tool",
        "nav": "Market dashboard",
        "title": "NIFTY market dashboard and mood score",
        "description": "See NIFTY, BANKNIFTY, SENSEX and India VIX cards, a Market mood score, sector and Nifty 50 heatmaps, "
                       "global cues and top movers on one live screen.",
        "intent": "commercial",
        "h1": "Market dashboard: the whole Indian market on one screen",
        "lead": "Open one screen and see where the Indian market stands: index cards, a Market mood score built from "
                "breadth, VIX, PCR and sector money, two heatmaps, global cues and today's movers, each with its time.",
        "proof": [
            "Market mood scored from breadth, VIX, PCR and sector money",
            "Covers NIFTY 500 and F&O stocks",
            "Closed market keeps the last prices with their time",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's Market dashboard shows Indian index and F&O traders the whole market on one "
                   "screen: index cards, a Market mood score, sector and Nifty 50 heatmaps, global cues and top movers. "
                   "It describes the market and gives no tips. " + PRICE,
        "sections": [
            {
                "h2": "What does the Samatryx market dashboard show?",
                "answer": "The Market dashboard is the first screen after you sign in. It shows index cards, a Market "
                          "mood score, global cues, a sector heatmap, a Nifty 50 heatmap, market movers and breadth by "
                          "group. It covers NIFTY 500 and F&O stocks, and the header shows the time of the latest "
                          "prices in IST.",
                "blocks": [
                    {"type": "steps", "items": [
                        "Check the data badge: Live, Late, Stopped or Closed, with the time of the last update.",
                        "Read the index cards for the day's change in NIFTY, BANKNIFTY, SENSEX and India VIX.",
                        "Read Market mood to see breadth, VIX, PCR and sector money in one score.",
                        "Click a sector on the heatmap to trace its money on the Money Flow page.",
                        "Click any stock to open its card with price, chart and levels.",
                    ]},
                ],
                "h3": [{
                    "h3": "Which indices appear on the index cards?",
                    "answer": "The dashboard has cards for NIFTY, SENSEX, BANKNIFTY, FINNIFTY, MIDCPNIFTY, NIFTY NEXT "
                              "50, NIFTY 500 and INDIA VIX. Each card shows the last price and the change for the day. "
                              "A card waits until the exchange feed has a price for it, so an index is never shown "
                              "with a made-up zero.",
                }],
            },
            {
                "h2": "How is the Market mood score worked out?",
                "answer": "Market mood combines four parts into one score from −100 to +100: breadth, the change in "
                          "India VIX, the put–call ratio across all strikes, and sector money. Breadth carries 35 parts "
                          "of the weight and the other three carry 15 parts each. A part with no data is left out and "
                          "the rest are rescaled.",
                "blocks": [
                    {"type": "table", "head": ["Part", "What it measures", "Weight"], "rows": [
                        ["Breadth", "Stocks up against stocks down, as a share of all stocks that moved", "35"],
                        ["India VIX", "Today's change in VIX; a rising VIX lowers the score", "15"],
                        ["PCR (all strikes)", "Put OI ÷ call OI; a reading above 1 raises the score", "15"],
                        ["Sector money", "Sectors with money flowing in against sectors with money flowing out", "15"],
                    ]},
                ],
                "h3": [{
                    "h3": "What do the Market mood labels mean?",
                    "answer": "The label names the band the score falls in. Above +50 reads Strong bullish, +18 to +50 "
                              "reads Bullish, −18 to +18 reads Neutral / range, −50 to −18 reads Bearish and below −50 "
                              "reads Strong bearish. The label describes conditions right now. It is not a forecast "
                              "and not a signal to trade.",
                    "blocks": [
                        {"type": "table", "head": ["Score", "Label"], "rows": [
                            ["Above +50", "Strong bullish"], ["+18 to +50", "Bullish"], ["−18 to +18", "Neutral / range"],
                            ["−50 to −18", "Bearish"], ["Below −50", "Strong bearish"],
                        ]},
                    ],
                }],
            },
            {
                "h2": "How do I read the sector heatmap?",
                "answer": "Each tile is one sector, coloured by the average move of its stocks today: green for gains "
                          "and red for falls. Click a sector to open Money Flow with that sector traced, so you can see "
                          "which of its stocks carry the move and whether money is flowing into or out of it.",
                "h3": [{
                    "h3": "Why are some boxes bigger on the Nifty 50 heatmap?",
                    "answer": "On the Nifty 50 heatmap, box size is the stock's weight in the index and colour is its "
                              "move today. A large green box lifts NIFTY more than a small box moving by the same "
                              "percentage. Click any box to open that stock's card with its price, chart and levels.",
                }],
            },
            {
                "h2": "What global cues does the dashboard show?",
                "answer": "Global cues is a TradingView quote widget. It lists Dow Jones, S&P 500 and Nasdaq 100 from "
                          "the US overnight session, Nikkei 225, Hang Seng and China A50 from Asia, FTSE 100 and DAX "
                          "from Europe, plus Brent crude, gold, USD/INR, the dollar index and the US 10-year note price.",
                "blocks": [
                    {"type": "note", "text": "Global moves are shown next to Market mood but are not part of the score. "
                                             "Europe shows live prices from 13:30 IST."},
                ],
                "h3": [{
                    "h3": "Does the dashboard show GIFT Nifty or FII and DII data?",
                    "answer": "No. GIFT Nifty is not available in the free TradingView widget, so it is left out rather "
                              "than replaced with a stand-in. FII and DII flows and delivery percentage are not "
                              "available to Samatryx either, so the dashboard leaves them out instead of guessing "
                              "at them.",
                }],
            },
            {
                "h2": "Which lists appear under Market movers?",
                "answer": "Market movers has ten lists: Gainers, Losers, Most active by traded value, Volume shockers, "
                          "Gap up, Gap down, 52-week high, 52-week low, Upper circuit and Lower circuit. Each row shows "
                          "the stock, its move and a short note, such as crores traded or how far it sits from its "
                          "52-week high.",
                "blocks": [
                    {"type": "table", "head": ["List", "Which stocks it shows"], "rows": [
                        ["Gainers and Losers", "Biggest rises and falls today, with crores traded"],
                        ["Most active ₹", "Highest traded value today"],
                        ["Volume shockers", "Volume running at 2 times its normal pace or more"],
                        ["Gap up and Gap down", "Opened 0.75% or more above or below the last close"],
                        ["52W high and 52W low", "Within 1.5% of the 52-week high or low"],
                        ["Upper and Lower circuit", "Non-F&O stocks within 1.5% of their price band"],
                    ]},
                ],
                "h3": [{
                    "h3": "How often does the dashboard update?",
                    "answer": "The market worker publishes a fresh snapshot every few seconds, and the dashboard reads "
                              "it about every 5 seconds while the page is open. Every panel uses the same snapshot, so "
                              "the numbers agree. The data badge shows Live, Late, Stopped or Closed with the time of "
                              "the last update.",
                }],
            },
        ],
        "faqs": [
            {"q": "What does the dashboard show when the market is closed?",
             "a": "It keeps the last prices from the close, with their time, and the badge reads Closed. You do not see "
                  "zeros or an empty screen on a weekend or a holiday. When the market opens at 09:15 IST, the cards, "
                  "heatmaps and movers start updating again on their own."},
            {"q": "Can I use the dashboard on my phone?",
             "a": phone_answer("On a phone the dashboard", "stacks its panels in one column, and the Dashboard is in "
                                                           "the bottom menu.")},
            {"q": "How much does the Samatryx dashboard cost?", "a": cost_answer("The Market dashboard")},
            {"q": "Where do the dashboard prices come from?",
             "a": "Indian prices, open interest and candles come from the exchange feed through Samatryx's market-data "
                  "provider. Global quotes come from TradingView widgets loaded in your browser. Every panel shows the "
                  "time of its data, and the badge tells you when the feed is late or has stopped."},
            {"q": "Does the Market mood score tell me when to buy or sell?",
             "a": "No. Samatryx Terminal describes the market and gives no buy or sell advice. The mood score sums up "
                  "breadth, VIX, PCR and sector money at this moment. Patterns describe the past and the present, they "
                  "cannot predict the future, and every trading decision stays your own."},
            {"q": "Who is the market dashboard for?",
             "a": "It is for Indian index and F&O traders who want one calm view of the market before they open the "
                  "option chain or the charts. It suits anyone who follows NIFTY, BANKNIFTY or SENSEX every day and "
                  "wants breadth, sectors and global cues in one place."},
        ],
        "related": ["/tools/index-analysis/", "/tools/stock-scanner/", "/guides/vwap-market-breadth/",
                    "/guides/put-call-ratio/", "/pricing/"],
        "sources": [],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },

    # ------------------------------------------------------------------------------------------- 2. Index analysis
    {
        "path": "/tools/index-analysis/",
        "kind": "tool",
        "nav": "Index analysis",
        "title": "NIFTY index analysis and daily levels",
        "description": "One market light per index, spot and futures side by side, expiry dates and daily pivot levels "
                       "from the last session for NIFTY, BANKNIFTY and SENSEX.",
        "intent": "commercial",
        "h1": "Index analysis: market light, futures and daily levels",
        "lead": "See NIFTY, BANKNIFTY and SENSEX with one market light each, the spot price next to the futures, the "
                "next expiry dates and where the price sits against the day's pivot levels.",
        "proof": [
            "Three light labels, with the reasons shown",
            "Levels from the previous session's high, low and close",
            "Futures always named in full, like NIFTY FUT DEC",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's Indices page gives Indian index and F&O traders one market light per index, "
                   "spot and futures side by side, expiry dates and daily pivot levels for NIFTY, BANKNIFTY and SENSEX. "
                   "It describes conditions and never suggests trades. " + PRICE,
        "sections": [
            {
                "h2": "What is the market light on the Indices page?",
                "answer": "The market light is a three-colour summary for NIFTY, BANKNIFTY and SENSEX. It reads Signals "
                          "mostly agree, Mixed signals or High-risk conditions. It combines the futures price direction "
                          "over about 30 minutes, futures and option positions near the current price, the time of day "
                          "and the health of the data feed.",
                "blocks": [
                    {"type": "table", "head": ["Label", "When it shows"], "rows": [
                        ["Signals mostly agree", "Price direction and futures and option positions point the same way."],
                        ["Mixed signals", "Price is flat, positions are not clearly on one side, or the two point "
                                          "different ways."],
                        ["High-risk conditions", "Data is late, it is the first 15 minutes, the last hour of an expiry "
                                                 "day, price and positions disagree, or there is big news."],
                    ]},
                    {"type": "note", "text": "Open More details on any index card to read the exact reasons under "
                                             "Why this light."},
                ],
                "h3": [{
                    "h3": "What makes the light show High-risk conditions?",
                    "answer": "Any one of these turns the light to High-risk conditions: the data is late, it is the "
                              "first 15 minutes after the 09:15 IST open, it is after 14:30 IST on an expiry day, price "
                              "and big players disagree, or a big-news note is set for the day. The card lists the "
                              "exact reason.",
                }],
            },
            {
                "h2": "Why does Samatryx show spot and futures separately?",
                "answer": "Spot is the index value itself, such as NIFTY. Futures are a separate contract that usually "
                          "trades at a premium or a discount to spot. Samatryx never lets one stand in for the other: "
                          "the index card shows spot, and futures always carry their full name, such as NIFTY FUT DEC, "
                          "with their own expiry.",
                "h3": [{
                    "h3": "What does the futures position line mean?",
                    "answer": "It compares futures open interest with the last session and the futures price with its "
                              "last close. Rising open interest with a rising price reads Futures positions rising "
                              "with price. Rising open interest with a falling price reads Futures positions rising as "
                              "price falls. Anything else reads No clear position change.",
                    "blocks": [
                        {"type": "dl", "items": [
                            ["Futures positions rising with price", "Open interest above the last session and price "
                                                                    "above the last close."],
                            ["Futures positions rising as price falls", "Open interest above the last session and price "
                                                                        "below the last close."],
                            ["No clear position change", "Any other mix, or no last-session open interest to compare "
                                                         "with yet."],
                        ]},
                    ],
                }],
            },
            {
                "h2": "How are the daily pivot levels calculated?",
                "answer": "Samatryx uses the standard floor-pivot formulas on the previous completed session's spot "
                          "high (H), low (L) and close (C). The pivot P is (H + L + C) ÷ 3, with resistances R1 to R3 "
                          "above it and supports S1 to S3 below. If the close is not between the low and the high, the "
                          "page shows Levels not available.",
                "blocks": [
                    {"type": "table", "head": ["Level", "Formula"], "rows": [
                        ["P", "(H + L + C) ÷ 3"], ["R1", "2 × P − L"], ["S1", "2 × P − H"], ["R2", "P + (H − L)"],
                        ["S2", "P − (H − L)"], ["R3", "H + 2 × (P − L)"], ["S3", "L − 2 × (H − P)"],
                    ]},
                ],
                "h3": [{
                    "h3": "What does “Between S1 and R1” mean?",
                    "answer": "It is the position label under the levels. The page names the highest resistance the "
                              "price is above, such as Above R2, or the lowest support it is below, such as Below S1. "
                              "When the price sits inside S1 and R1, the label reads Between S1 and R1. It states a "
                              "position, not a direction.",
                }],
            },
            {
                "h2": "Which expiry dates does the Indices page show?",
                "answer": "Each index card shows the next options expiry read from the listed contracts, for example "
                          "Weekly options expire today, and the futures expiry read from the futures contract shown. "
                          "The Expiry calendar lists the next three expiries for each index and marks them Today, "
                          "Tomorrow or by weekday and date.",
                "h3": [{
                    "h3": "What are CPR and Camarilla levels on the Levels tab?",
                    "answer": "CPR, the central pivot range, is the band between (H + L) ÷ 2 and 2 × P minus that value. "
                              "The Levels tab draws it with its width as a percentage of P. Camarilla H3, H4, L3 and L4 "
                              "sit at the close plus or minus 1.1 times the previous day's range, divided by 4 or by 2.",
                }],
            },
            {
                "h2": "What are the session phases on the Levels tab?",
                "answer": "The Levels and session phases tab splits the cash session, 09:15 to 15:30 IST, into five "
                          "named phases, so the time of day is always in view. The first 15 minutes are when the opening "
                          "range forms. The last 45 minutes, from 14:45 IST, carry the note that fast price moves are "
                          "common.",
                "blocks": [
                    {"type": "table", "head": ["Time (IST)", "Phase"], "rows": [
                        ["09:15 to 09:30", "Opening range forms"], ["09:30 to 11:30", "Trend window"],
                        ["11:30 to 13:30", "Lunch chop"], ["13:30 to 14:45", "Europe opens · second move"],
                        ["14:45 to 15:30", "Last 45 minutes: fast price moves are common"],
                    ]},
                    {"type": "note", "text": "Index futures and options trade on until 15:45 IST, except contracts "
                                             "expiring that day, which stop at 15:30 IST."},
                ],
                "h3": [{
                    "h3": "Does the market light predict where NIFTY will go?",
                    "answer": "No. The light describes conditions at this moment from price, positions, the time of day "
                              "and data health. Patterns and levels describe the past and the present, and they can be "
                              "wrong. Samatryx Terminal gives no buy or sell advice, and every trading decision is "
                              "your own.",
                }],
            },
        ],
        "faqs": [
            {"q": "Which indices have a market light?",
             "a": "NIFTY, BANKNIFTY and SENSEX each get a market light, a futures position line and daily levels. Each "
                  "card also shows the three put–call ratios for the nearest expiry, with the time they were measured. "
                  "FINNIFTY and MIDCPNIFTY appear on the option chain and straddle pages instead."},
            {"q": "What are the trading hours for NIFTY futures and options?",
             "a": "From 7 Dec 2026, index futures and options trade from 09:15 to 15:45 IST, except contracts expiring "
                  "that day, which stop at 15:30 IST. The cash market runs from 09:15 to 15:30 IST. The market light "
                  "stays live until the derivatives close and then reads Market closed."},
            {"q": "How often does the Indices page update?",
             "a": "The index cards refresh every 30 seconds, and the spot price on each card carries its own time in "
                  "IST. The light and its reasons are rebuilt from fresh data each time. When data is more than 10 "
                  "seconds old the badge reads Late, and after 60 seconds Stopped."},
            {"q": "What does the Indices page show after the market closes?",
             "a": "The light turns grey and reads Market closed, with the note Showing the last trading session. The "
                  "cards keep the last spot and futures prices from the close with their time, never zero. Daily "
                  "levels stay on screen from the last completed session, and the expiry dates stay current."},
            {"q": "Can I use the Indices page on my phone?",
             "a": phone_answer("On a phone you", "swipe across the index cards, each with its light, futures line "
                                                 "and expiry.")},
            {"q": "How much does the Indices page cost?", "a": cost_answer("The Indices page")},
            {"q": "Who is the Indices page for?",
             "a": "It is for Indian index and F&O traders who follow NIFTY, BANKNIFTY or SENSEX and want spot, futures, "
                  "expiry dates and daily levels in one place, described in plain words. Samatryx shows conditions and "
                  "levels; it does not mark entries, exits or targets on them."},
        ],
        "related": ["/tools/dashboard/", "/tools/option-chain/", "/guides/pivot-levels/",
                    "/guides/market-timings-expiry-days/", "/pricing/"],
        "sources": [],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },

    # ---------------------------------------------------------------------------------------------- 3. Option chain
    {
        "path": "/tools/option-chain/",
        "kind": "tool",
        "nav": "Option chain",
        "title": "NIFTY option chain with OI and PCR",
        "description": "Live option chain for NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX: OI and OI change by "
                       "strike, build-up labels, three PCRs and max pain.",
        "intent": "commercial",
        "h1": "Option chain with open interest, build-up and PCR",
        "lead": "Open the chain at the ATM strike with 15 strikes on each side. See open interest, OI change and "
                "build-up for every strike, three put–call ratios, max pain and ATM IV, each with its time.",
        "proof": [
            "OI recorded every 3 minutes during market hours",
            "Opens at ATM with 15 strikes each side",
            "Three PCRs, each with its expiry and time",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's option chain shows Indian index and F&O traders open interest, OI change, "
                   "build-up labels, three put–call ratios and max pain for NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and "
                   "SENSEX, with OI recorded every 3 minutes. " + PRICE,
        "sections": [
            {
                "h2": "What does the Samatryx option chain show?",
                "answer": "For each strike it shows calls on the left and puts on the right: build-up for the chosen "
                          "window, OI change for that window, open interest, OI change for the day, volume, implied "
                          "volatility, last price and delta. Above the table sit spot, the ATM strike, expiry, three "
                          "PCRs, max pain, ATM IV and total call and put OI.",
                "blocks": [
                    {"type": "dl", "items": [
                        ["Build-up", "Long Build-up, Short Build-up, Short Covering or Long Unwinding over the chosen "
                                     "window."],
                        ["ΔOI window", "Change in open interest over the last 3, 6, 15, 30 or 60 minutes."],
                        ["OI", "Open interest: contracts still open at that strike, with a bar sized against the "
                               "biggest OI on that side."],
                        ["ΔOI day", "Change in open interest since the previous session's close."],
                        ["Vol", "Contracts traded today."],
                        ["IV", "Implied volatility, in percent."],
                        ["LTP", "Last traded price of the option."],
                        ["Δ (delta)", "How much the premium moves for a one-point move in the index."],
                    ]},
                ],
                "h3": [{
                    "h3": "How often does the OI data update?",
                    "answer": "Samatryx records open interest every 3 minutes while index options trade, 09:15 to 15:45 "
                              "IST, for the two nearest expiries of each index. While the market is open, the chain's "
                              "prices also refresh from live quotes every 3 seconds. The header shows the time of each "
                              "recording, so you know how fresh the OI is.",
                }],
            },
            {
                "h2": "How do I read OI build-up in the option chain?",
                "answer": "Build-up compares the change in an option's premium with the change in its open interest "
                          "over the window you pick. Rising premium with rising OI is Long Build-up. Falling premium "
                          "with rising OI is Short Build-up. Rising premium with falling OI is Short Covering. Falling "
                          "premium with falling OI is Long Unwinding.",
                "blocks": [
                    {"type": "table", "head": ["Premium", "Open interest", "Label"], "rows": [
                        ["Up", "Up", "Long Build-up"], ["Down", "Up", "Short Build-up"],
                        ["Up", "Down", "Short Covering"], ["Down", "Down", "Long Unwinding"],
                    ]},
                ],
                "h3": [{
                    "h3": "What is the difference between OI change for the day and for the window?",
                    "answer": "ΔOI day compares open interest now with the previous session's closing OI, so it shows "
                              "the whole day's change in positions. ΔOI window compares it with the recording 3, 6, 15, "
                              "30 or 60 minutes ago, so it shows what changed recently. The build-up labels follow the "
                              "window you choose, 15 minutes by default.",
                }],
            },
            {
                "h2": "What is a good PCR for NIFTY?",
                "answer": "There is no single good number. PCR is put open interest divided by call open interest. A "
                          "reading above 1 means more puts than calls are open, and below 1 the opposite. What a "
                          "reading means depends on the expiry, the strikes counted and the day, so compare it with "
                          "its own recent values.",
                "h3": [{
                    "h3": "Why does Samatryx show three PCR figures?",
                    "answer": "Each one answers a different question. PCR (all strikes) covers every listed strike of "
                              "one expiry. PCR (ATM ±2) covers the ATM strike and two strikes on each side. PCR (change "
                              "in OI) divides today's change in put OI by the change in call OI, and reads Not "
                              "available when either change is zero or negative.",
                    "blocks": [
                        {"type": "table", "head": ["Name", "How it is worked out"], "rows": [
                            ["PCR (all strikes)", "Total put OI ÷ total call OI, every listed strike of one expiry"],
                            ["PCR (ATM ±2)", "Put OI ÷ call OI for the ATM strike and two strikes each side"],
                            ["PCR (change in OI)", "Change in put OI ÷ change in call OI since the previous session"],
                        ]},
                    ],
                }],
            },
            {
                "h2": "What is max pain in the option chain?",
                "answer": "Max pain is the expiry price at which all option buyers together would receive the least, "
                          "worked out from the open interest of every strike in the chain. Samatryx refreshes the far "
                          "strikes once a minute for this figure. It is a calculation from today's positions, not a "
                          "forecast of where the index will settle.",
                "h3": [{
                    "h3": "What does ATM IV tell me?",
                    "answer": "ATM IV is the implied volatility of the at-the-money options, in percent a year, worked "
                              "out from their prices with a standard option-pricing formula. A higher IV means options "
                              "are priced for bigger moves. Compare it with earlier in the day or the week to see "
                              "whether options are getting dearer or cheaper.",
                }],
            },
            {
                "h2": "What does the OI Trend tab in OI Analysis show?",
                "answer": "OI Trend charts the change in call and put open interest through the day for the ATM strike "
                          "and 5, 7, 10 or 15 strikes on each side, at 3, 6, 15, 30 or 60-minute points. It shows Put "
                          "minus Call, the PCR (change in OI) at each point, and when the index breaks the day's high "
                          "or low.",
                "h3": [{
                    "h3": "Can I see the option chain after the market closes?",
                    "answer": "Yes. After the close the chain shows the last recording of the day with its time, marked "
                              "closed — last print, never zeros. Open interest recordings are kept for 14 days. To look "
                              "back at earlier sessions, the Straddle chart lets you pick a recorded day for each index "
                              "and expiry.",
                }],
            },
        ],
        "faqs": [
            {"q": "Which indices and expiries does the option chain cover?",
             "a": "It covers NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX. The expiry list shows every listed "
                  "expiry, with the nearest one marked. Open interest is recorded for the two nearest expiries of each "
                  "index; other expiries read no data yet until recordings exist for them."},
            {"q": "Can I see the whole chain, not just the strikes near ATM?",
             "a": "Yes. The chain opens on the ATM strike with 15 strikes on each side, 31 rows in all, and centres "
                  "itself on ATM. Switch the strikes control to Whole chain to see every listed strike. Your choice and "
                  "your build-up window are remembered with your settings."},
            {"q": "Is the strike with the highest call OI a resistance level?",
             "a": "Many traders read the strike with the most call open interest as a level where call writers are "
                  "active, and the strike with the most put open interest the same way below. Samatryx shows those "
                  "numbers and how they change. Positions shift during the day, so OI shows where positions sit, not "
                  "where price will stop."},
            {"q": "Does the option chain work on a phone?",
             "a": phone_answer("The option chain", "is sized for a phone screen, and you scroll sideways for more "
                                                   "columns.")},
            {"q": "How much does the option chain cost?", "a": cost_answer("The option chain")},
            {"q": "Who is the option chain for?",
             "a": "It is for Indian index option traders who read open interest, PCR and build-up before they decide "
                  "anything for themselves. Samatryx describes positions and gives no buy or sell advice. SEBI's "
                  "August 2026 study found that 87.7% of individual F&O traders made net losses in FY26."},
        ],
        "related": ["/guides/open-interest-option-chain/", "/guides/put-call-ratio/", "/tools/straddle-chart/",
                    "/tools/index-analysis/", "/pricing/"],
        "sources": [SEBI_STUDY],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },

    # -------------------------------------------------------------------------------------------- 4. Straddle chart
    {
        "path": "/tools/straddle-chart/",
        "kind": "tool",
        "nav": "Straddle chart",
        "title": "Live ATM straddle chart for NIFTY",
        "description": "ATM straddle and strangle prices recorded every minute for NIFTY, BANKNIFTY, FINNIFTY, "
                       "MIDCPNIFTY, SENSEX and BANKEX, three expiries each, with alerts.",
        "intent": "commercial",
        "h1": "ATM straddle chart: call plus put premium through the day",
        "lead": "Follow the ATM call plus put premium minute by minute for six indices and three expiries each, with "
                "strangles, VWAP, a strike table and your own straddle level marked on the chart.",
        "proof": [
            "Recorded every minute for six indices",
            "Three nearest expiries for each index",
            "Straddle level alerts in the app, Telegram and email",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's Straddle chart shows Indian index and F&O traders the ATM call plus put "
                   "premium, recorded every minute for NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX and BANKEX, three "
                   "expiries each, with strangles and level alerts. " + PRICE,
        "sections": [
            {
                "h2": "What is an ATM straddle price?",
                "answer": "It is the at-the-money call premium plus the at-the-money put premium for the same strike "
                          "and expiry. Samatryx picks the ATM strike nearest the synthetic future, which is strike plus "
                          "call minus put at the strike nearest spot, so a gap between spot and futures does not pick "
                          "the wrong strike.",
                "h3": [{
                    "h3": "Why does the ATM strike shift during the day?",
                    "answer": "As the index moves, a different strike becomes the nearest to the synthetic future, and "
                              "the straddle line follows it to that strike. Circles on the line mark each shift, and "
                              "the ATM Shift series keeps those points visible, so a jump in the line is explained "
                              "rather than hidden.",
                }],
            },
            {
                "h2": "What does the straddle price tell me about the expected move?",
                "answer": "The ATM straddle is what the options market charges for a move in either direction until "
                          "expiry, and Samatryx also shows it as a percentage of spot. Many traders read the strike "
                          "plus and minus the straddle as the break-even range at expiry. It is a price set by buyers "
                          "and sellers, not a forecast.",
                "h3": [{
                    "h3": "Why does the straddle premium fall through the day?",
                    "answer": "Both options lose time value as expiry gets closer, so if the index stays still and "
                              "implied volatility holds, the straddle drifts lower. A sharp move in the index or a rise "
                              "in implied volatility can lift it instead. The chart lets you compare the line with "
                              "India VIX and the day's average.",
                }],
            },
            {
                "h2": "Which indices and expiries does the straddle chart cover?",
                "answer": "Samatryx records the ATM straddle and strangles every minute for NIFTY, BANKNIFTY, FINNIFTY, "
                          "MIDCPNIFTY, SENSEX and BANKEX, for the three nearest expiries of each index. While the "
                          "market is open, a live quote adds the latest point and refreshes the strike table between "
                          "the one-minute recordings.",
                "blocks": [
                    {"type": "table", "head": ["What", "Detail"], "rows": [
                        ["Indices", "NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX and BANKEX"],
                        ["Expiries", "The three nearest for each index"],
                        ["Recording", "Every minute from 09:15 to 15:45 IST (15:30 for contracts expiring that day)"],
                        ["History", "Recorded days from the last 14 days"],
                        ["Strike table", "The ATM strike and 15 strikes on each side"],
                    ]},
                ],
                "h3": [{
                    "h3": "What are the strangle lines OTM 1 to OTM 7?",
                    "answer": "OTM n pairs the call n strikes above ATM with the put n strikes below it, so OTM 1 is the "
                              "nearest strangle and OTM 7 the widest. ITM 1 pairs the call one strike below ATM with "
                              "the put one strike above. Tick Strangles to draw them next to the ATM straddle.",
                }],
            },
            {
                "h2": "How do I read the straddle chart?",
                "answer": "Pick the index and expiry, then choose an interval and a line or candle view. The main line "
                          "is the ATM straddle. Compare it with Avg straddle and VWAP to see whether the premium is "
                          "above or below the day's typical level, and switch on Spot or India VIX for context.",
                "blocks": [
                    {"type": "steps", "items": [
                        "Open Options, then Straddle Chart.",
                        "Pick an index and one of its three nearest expiries.",
                        "Choose an interval of 1, 2, 3, 5, 10, 15 or 30 minutes, as a line or as candles.",
                        "Turn series on or off: ATM Straddle, ATM Shift, Avg Straddle, VWAP, Spot, Synthetic and India VIX.",
                        "Show 1, 2 or 4 charts to compare indices side by side.",
                    ]},
                ],
                "h3": [{
                    "h3": "What are straddle VWAP and Avg straddle?",
                    "answer": "Straddle VWAP adds the ATM call's and the ATM put's average traded prices for the day, so "
                              "it reflects where volume actually traded. Avg straddle is the running average of the "
                              "straddle price since the open. Both are reference lines to compare the current premium "
                              "with, not levels to act on.",
                }],
            },
            {
                "h2": "How do straddle level alerts work?",
                "answer": "Save a level for an index and Samatryx watches its nearest-expiry ATM straddle. When the "
                          "straddle crosses your level, you get one alert that day, with the same text in the app, on "
                          "Telegram and by email. Straddle alerts work for NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and "
                          "SENSEX.",
                "blocks": [
                    {"type": "note", "text": "Your saved level is drawn on the chart as a dashed line marked Alert."},
                ],
                "h3": [{
                    "h3": "What does the strike table show?",
                    "answer": "Strikes around ATM lists the ATM strike and 15 strikes on each side. Each row shows call "
                              "OI, call price, the strike, put price, put OI and the straddle price at that strike. It "
                              "shows how premium and open interest change as you move away from the ATM strike.",
                }],
            },
        ],
        "faqs": [
            {"q": "Can I see the straddle chart for previous days?",
             "a": "Yes. When an expiry has more than one recorded day, a day picker appears next to the expiry, with "
                  "the latest day marked. Minute recordings are kept for 14 days. Days recorded before minute "
                  "recording began are drawn from 3-minute open interest snapshots, and the page says so."},
            {"q": "What does the straddle chart show when the market is closed?",
             "a": "It shows the last recorded day in full, with the last straddle price and the time it was recorded, "
                  "never zero or a blank chart. The watch strip at the top keeps each index's latest straddle and its "
                  "share of spot until the next session opens at 09:15 IST."},
            {"q": "What is the indicative close on the straddle panel?",
             "a": "It averages the ATM straddle over the last half hour of trading: 15:15 to 15:45 IST, or 15:00 to "
                  "15:30 IST for contracts expiring that day. The panel shows the window and whether the figure starts "
                  "later, is forming or is final, so one late trade cannot swing it much."},
            {"q": "Can I use the straddle chart on my phone?",
             "a": phone_answer("The straddle chart", "fits a phone screen, and the strike table scrolls sideways.")},
            {"q": "How much does the straddle chart cost?", "a": cost_answer("The Straddle chart")},
            {"q": "Who is the straddle chart for?",
             "a": "It is for Indian index option traders who follow how option premium changes through the day. "
                  "Samatryx describes premium and gives no buy or sell advice. Options carry high risk: SEBI's August "
                  "2026 study found 87.7% of individual options traders made net losses in FY26."},
        ],
        "related": ["/guides/straddle-price-expected-move/", "/tools/option-chain/", "/tools/price-alerts/",
                    "/guides/market-timings-expiry-days/", "/pricing/"],
        "sources": [SEBI_STUDY],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },

    # ---------------------------------------------------------------------------------------------- 5. Stock scanner
    {
        "path": "/tools/stock-scanner/",
        "kind": "tool",
        "nav": "Stock scanner",
        "title": "Intraday stock scanner with 13 checks",
        "description": "Scan NIFTY 500 and F&O stocks with 13 checks on 1, 3 or 5-minute bars, see sector money flow, "
                       "VWAP and futures build-up, and index breadth.",
        "intent": "commercial",
        "h1": "Intraday scanner, Money Flow and Index Stocks",
        "lead": "See which stocks have most of 13 checks pointing the same way, which sectors money is moving into or "
                "out of, and how the stocks inside NIFTY 50, BANK NIFTY and SENSEX are moving.",
        "proof": [
            "13 checks per stock on 1, 3 or 5-minute bars",
            "Scanner list worked out once a minute",
            "Sector verdicts from money flow, VWAP and futures build-up",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's scanner pages show Indian index and F&O traders which NIFTY 500 and F&O stocks "
                   "have most of 13 checks agreeing, where sector money is flowing and how index stocks move. They "
                   "describe the market, not trades. " + PRICE,
        "sections": [
            {
                "h2": "What does the intraday scanner check?",
                "answer": "The scanner runs 13 checks on every stock: VWAP, EMA 9/21, Supertrend (10, 3), RSI 14, MACD, "
                          "opening-range breakout, CPR, previous-day high and low, volume pace, OI build-up, relative "
                          "strength against NIFTY, position in the day's range and sector money flow. Each check reads "
                          "up, down or neutral.",
                "blocks": [
                    {"type": "table", "head": ["Check", "Reads up when"], "rows": [
                        ["VWAP", "Price is more than 0.05% above VWAP"],
                        ["EMA 9/21", "The 9-bar average is above the 21-bar average"],
                        ["Supertrend (10, 3)", "Supertrend is in its up phase"],
                        ["RSI 14", "RSI is above 55 (below 45 reads down)"],
                        ["MACD", "The 12/26/9 histogram is above zero"],
                        ["Opening range", "Price is above the first 15 minutes' high"],
                        ["CPR", "Price is above the central pivot range"],
                        ["PDH / PDL", "Price is above the previous day's high"],
                        ["Volume", "Volume runs at 1.5 times its normal pace or more on a rising day"],
                        ["OI build-up", "Futures show long build-up (F&O stocks only)"],
                        ["Relative strength", "The stock's % change is 0.3 or more ahead of NIFTY's"],
                        ["Day range", "Price is in the top quarter of the day's range"],
                        ["Sector flow", "Its sector's money-flow score is 15 or more"],
                    ]},
                    {"type": "note", "text": "Down readings mirror these rules. A check with too little data yet is "
                                             "shown dashed and left out of the count."},
                ],
                "h3": [{
                    "h3": "What does “12 of 13 checks up” mean?",
                    "answer": "It means 12 of the stock's 13 checks currently read up. The row shows one dot per check, "
                              "left to right in a fixed order: green for up, red for down, grey for neutral and dashed "
                              "when there is not yet enough data. The count describes agreement among indicators, not "
                              "what to do.",
                }],
            },
            {
                "h2": "How does a stock get into the Up or Down list?",
                "answer": "An up stock needs the core three checks, VWAP, Supertrend and EMA, all reading up, plus the "
                          "share of checks you choose, from 60% to 90%, reading up. At 80% or more only one check may "
                          "read down; below that, two may. At least six checks need data. Down stocks mirror these "
                          "rules.",
                "blocks": [
                    {"type": "list", "items": [
                        "Side: Up + down, Up only or Down only.",
                        "Indicators agreeing: 60%, 70%, 80% or 90%.",
                        "Bars: 1, 3 or 5 minutes.",
                        "Volume must confirm: the volume check has to agree as well.",
                        "Liquid only: F&O stocks, or ₹25 crore or more in typical or today's traded value.",
                    ]},
                ],
                "h3": [{
                    "h3": "What is the difference between 1, 3 and 5-minute bars?",
                    "answer": "The same 13 checks run on bars of the size you pick. One-minute bars react fastest, so "
                              "stocks enter and leave the list more often. Five-minute bars smooth out short swings "
                              "and change less often. Three minutes is the default, and your choice is saved with "
                              "your settings.",
                }],
            },
            {
                "h2": "What is Money Flow in Samatryx?",
                "answer": "Money Flow adds up traded value for each stock, counting it as positive when a trade prints "
                          "on an up-tick and negative on a down-tick. Samatryx sums it by sector for the day and for "
                          "the last 30 minutes, adds the share of stocks above VWAP and futures build-up, then names "
                          "each sector.",
                "h3": [{
                    "h3": "What do Smart money in and Distributing mean?",
                    "answer": "They are sector verdicts from a score that weighs today's money flow, the last 30 "
                              "minutes' flow, the share of stocks above VWAP and futures build-up. A score of 35 or more "
                              "reads Smart money in, 15 to 35 Accumulating, −15 to 15 Neutral, −35 to −15 Distributing "
                              "and −35 or less Smart money out.",
                    "blocks": [
                        {"type": "note", "text": "Delivery percentage is not available to Samatryx, so the verdict "
                                                 "rests on money flow, VWAP and futures build-up only."},
                    ],
                }],
            },
            {
                "h2": "What does the Index Stocks page show?",
                "answer": "Index Stocks, a tab under Indices, shows how each stock inside NIFTY 50, BANK NIFTY and "
                          "SENSEX is moving. It has a breadth gauge with the share of stocks up, bars for each stock's "
                          "move and each sector's average, and gainers and losers tables with futures build-up, checks "
                          "agreeing and position against VWAP.",
                "h3": [{
                    "h3": "How can I see which stocks are moving NIFTY?",
                    "answer": "Sector contribution on the Index Analysis page shows the index points each sector added "
                              "or took away since yesterday's close, using index weights. Open a sector to see its "
                              "stocks with their own price move, weight and points. On the Nifty 50 heatmap, box size "
                              "shows each stock's weight.",
                }],
            },
            {
                "h2": "What is VWAP and why does the scanner use it?",
                "answer": "VWAP is the volume-weighted average price since the start of the trading day. Price above "
                          "VWAP means the stock trades above the day's average traded price; below means under it. "
                          "VWAP is one of the scanner's core three checks, and a band of 0.05% either side of it counts "
                          "as neutral.",
                "h3": [{
                    "h3": "What does futures build-up mean for a stock?",
                    "answer": "For F&O stocks, build-up compares today's price change with the change in futures open "
                              "interest since the previous session. Price up with OI up is long build-up, price down "
                              "with OI up is short build-up, price up with OI down is short covering, and price down "
                              "with OI down is long unwinding.",
                }],
            },
        ],
        "faqs": [
            {"q": "Does the scanner tell me what to buy or sell?",
             "a": "No. The scanner shows where indicators agree and labels the stock Up or Down. Samatryx Terminal gives "
                  "no buy or sell advice, no entries and no targets. The page itself says information only, not a "
                  "recommendation, and every trading decision stays your own."},
            {"q": "How often does the scanner update?",
             "a": "The scanner list is worked out once a minute from one-minute bars, and the page checks for a new list "
                  "every 30 seconds. Prices and Money Flow refresh about every 5 seconds. The time of the last scan is "
                  "shown with the list, and the badge shows whether the data is live."},
            {"q": "Which stocks does the scanner cover?",
             "a": "It covers NIFTY 500 and F&O stocks. You can narrow the list by segment and market cap with the "
                  "filters at the top, and Liquid only keeps F&O stocks or those with ₹25 crore or more in traded value. "
                  "The OI build-up check applies to F&O stocks only."},
            {"q": "What does the scanner show at the open and after the close?",
             "a": "Until 09:30 IST a note says the opening range is still forming and signals are early. From 14:45 IST "
                  "it notes that fast price moves are common in the last 45 minutes before the 15:30 cash close. After "
                  "the close, the last scan and prices stay on screen with their time instead of zeros."},
            {"q": "Can I use the scanner on my phone?",
             "a": phone_answer("The Scanner", "is in the phone's bottom menu, and its tables scroll sideways.")},
            {"q": "How much do the scanner pages cost?", "a": cost_answer("The scanner, Money Flow and Index Stocks")},
        ],
        "related": ["/guides/vwap-market-breadth/", "/tools/dashboard/", "/tools/live-charts/",
                    "/guides/open-interest-option-chain/", "/pricing/"],
        "sources": [],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },

    # ------------------------------------------------------------------------------------------------ 6. Live charts
    {
        "path": "/tools/live-charts/",
        "kind": "tool",
        "nav": "Live charts",
        "title": "Live Nifty and Bank Nifty charts",
        "description": "Live charts for Nifty 50 futures, Bank Nifty, India VIX, crude oil and USD/INR in 8 candle "
                       "sizes from 1 minute to 1 day, with indicators and full screen.",
        "intent": "commercial",
        "h1": "Live charts with indicators, drawing tools and full screen",
        "lead": "Six live charts on one screen: Nifty 50 futures, Bank Nifty, India VIX, crude oil, USD/INR and Dow "
                "futures. Pick from 8 candle sizes, add indicators, draw your own lines and open any chart full screen.",
        "proof": [
            "8 candle sizes, from 1 minute to 1 day",
            "Volume, SMA 20, EMA 50, VWAP, Bollinger Bands, RSI 14",
            "Dow futures chart from TradingView, with its own tools",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's Live Charts give Indian index and F&O traders six live charts, including Nifty 50 "
                   "futures, Bank Nifty and India VIX, in 8 candle sizes with indicators, horizontal lines and full "
                   "screen. " + PRICE,
        "sections": [
            {
                "h2": "Which charts does the Live Charts page show?",
                "answer": "Live Charts shows six charts on one screen: Dow Futures, Nifty 50 Futures, Bank Nifty, India "
                          "VIX, Crude Oil and USD/INR. Three fit across and two down on a laptop. Drag a chart by its "
                          "handle to change the order, and Samatryx remembers that order with your settings.",
                "blocks": [
                    {"type": "table", "head": ["Chart", "Where the prices come from"], "rows": [
                        ["Dow Futures", "TradingView widget, with TradingView's own tools"],
                        ["Nifty 50 Futures", "Exchange feed, NSE index futures"],
                        ["Bank Nifty", "Exchange feed, the NIFTY BANK index"],
                        ["India VIX", "Exchange feed, the INDIA VIX index"],
                        ["Crude Oil", "Exchange feed, MCX crude oil futures"],
                        ["USD / INR", "Exchange feed, NSE currency futures"],
                    ]},
                ],
                "h3": [{
                    "h3": "Why is the NIFTY chart a futures chart?",
                    "answer": "An index has no traded volume of its own, so volume and VWAP cannot be drawn on it. Nifty "
                              "50 Futures trade with volume, so those indicators work on that chart. The futures price "
                              "usually sits at a premium or discount to the NIFTY index, so check the Indices page for "
                              "the spot value.",
                }],
            },
            {
                "h2": "Which candle sizes can I choose?",
                "answer": "There are 8 candle sizes: 1 minute, 3 minutes, 5 minutes, 10 minutes, 15 minutes, 30 "
                          "minutes, 1 hour and 1 day. Each card shows 1m, 5m, 15m, 1h and 1D as quick buttons, with "
                          "the rest under the arrow. Each chart keeps its own candle size, saved with your settings.",
                "h3": [{
                    "h3": "Which chart types are available?",
                    "answer": "Each chart can be drawn as Candles, Bars, Line or Area, and Candles is the default. The "
                              "type, the indicators and your horizontal lines are saved for each chart on the device "
                              "you use. The small card and the full-screen view share them, so a change in one shows "
                              "in the other.",
                }],
            },
            {
                "h2": "Which indicators can I add to a chart?",
                "answer": "You can add Volume, SMA 20, EMA 50, VWAP, Bollinger Bands (20, 2) and RSI 14. They use their "
                          "standard definitions: simple and exponential moving averages, Bollinger Bands at 20 periods "
                          "and 2 standard deviations, and RSI with Wilder's smoothing. Volume is switched on by "
                          "default.",
                "blocks": [
                    {"type": "dl", "items": [
                        ["Volume", "Contracts or shares traded in each candle."],
                        ["SMA 20", "Simple average of the last 20 closes."],
                        ["EMA 50", "Exponential average of the last 50 closes, weighted to recent candles."],
                        ["VWAP", "Volume-weighted average price since the start of the trading day."],
                        ["Bollinger Bands (20, 2)", "A 20-period average with bands 2 standard deviations away."],
                        ["RSI 14", "Relative strength index over 14 candles, from 0 to 100."],
                    ]},
                ],
                "h3": [{
                    "h3": "Why does VWAP not show on some charts?",
                    "answer": "VWAP and Volume need traded volume, and an index such as Bank Nifty or India VIX has "
                              "none, so they stay off on those charts. VWAP also starts fresh each trading day, so it "
                              "shows only on intraday candle sizes, not on the 1-day chart. The indicator menu says why "
                              "an indicator is not available.",
                }],
            },
            {
                "h2": "Can I draw on Samatryx charts like on TradingView?",
                "answer": "In full screen you can draw horizontal lines at any price, up to 12 per chart, and zoom with "
                          "the mouse wheel. The legend shows the candle under the cursor, and you can save a picture "
                          "of the chart. The Dow Futures chart is TradingView's own widget and keeps TradingView's "
                          "drawing tools.",
                "h3": [{
                    "h3": "How do I open a chart full screen?",
                    "answer": "Click the full-screen button on any chart card. The chart opens larger with the same "
                              "candle size, type and indicators. Press Horizontal line, then click a price to place a "
                              "line. Close full screen to return to the six-chart view, and your lines stay on that "
                              "chart.",
                    "blocks": [
                        {"type": "steps", "items": [
                            "Open Charts and find the chart you want.",
                            "Click its full-screen button.",
                            "Choose the candle size, chart type and indicators.",
                            "Press Horizontal line and click a price to draw a line.",
                            "Save a picture of the chart if you want to keep it.",
                        ]},
                    ],
                }],
            },
            {
                "h2": "How often do the live charts update?",
                "answer": "Prices on the chart cards refresh every 3 seconds while the page is open, and candles reload "
                          "every minute. Each card shows the exchange and symbol its prices come from, and the data "
                          "badge reads Live, Late, Stopped or Closed with the time of the last update.",
                "h3": [{
                    "h3": "What do the charts show when the market is closed?",
                    "answer": "They keep the last candles and the last price from the close, with their time, never a "
                              "blank chart or a zero. When trading starts again, new candles join the same chart. Crude "
                              "oil follows MCX hours and USD/INR follows currency market hours, so their last candle "
                              "times can differ from NIFTY's.",
                }],
            },
        ],
        "faqs": [
            {"q": "Can I save my chart settings?",
             "a": "Yes. The order of the charts and each chart's candle size are saved with your account, so they follow "
                  "you to another device. Each chart's type, indicators and horizontal lines are saved on the device you "
                  "use. The small card and the full-screen view always share the same settings."},
            {"q": "Can I see a chart for a single stock?",
             "a": "Yes. Open any stock from the dashboard, the scanner or Money Flow, and its card shows a one-minute "
                  "chart with its price, its place in each list, its levels and the intraday checks. The Live Charts "
                  "page itself keeps its six market charts."},
            {"q": "Can I use Live Charts on my phone?",
             "a": phone_answer("On a phone the charts", "stack one under another, and Charts is in the bottom menu.")},
            {"q": "How much do Live Charts cost?", "a": cost_answer("Live Charts")},
            {"q": "Who are Live Charts for?",
             "a": "They are for Indian index and F&O traders who want NIFTY futures, Bank Nifty, India VIX and the main "
                  "global and commodity cues side by side, with standard indicators. The charts show prices and "
                  "indicators; Samatryx does not mark entries, exits or targets on them."},
        ],
        "related": ["/tools/dashboard/", "/tools/stock-scanner/", "/guides/vwap-market-breadth/",
                    "/guides/pivot-levels/", "/pricing/"],
        "sources": [],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },

    # -------------------------------------------------------------------------------------- 7. Price alerts, My Trading
    {
        "path": "/tools/price-alerts/",
        "kind": "tool",
        "nav": "Price alerts",
        "title": "NIFTY price alerts on Telegram and email",
        "description": "Set alerts for an index crossing yesterday's high or low, your own price levels or straddle "
                       "levels, sent in the app, on Telegram and by email.",
        "intent": "commercial",
        "h1": "Price alerts and My Trading: plain facts and your own limits",
        "lead": "Get a plain-fact alert when an index crosses yesterday's high or low, your own level or a straddle "
                "level. Plan trades against your own risk limits and keep a trade diary.",
        "proof": [
            "Each alert sent once per level per day",
            "Same text in the app, on Telegram and by email",
            "Plans checked only against limits you set",
        ],
        "cta": CTA,
        "summary": "Samatryx Terminal's price alerts tell Indian index and F&O traders, in plain facts, when an index "
                   "crosses yesterday's high or low, their own level or a straddle level. My Trading checks their plans "
                   "against their own limits. " + PRICE,
        "sections": [
            {
                "h2": "What price alerts can I set in Samatryx?",
                "answer": "There are three kinds: an index spot crossing yesterday's high or low, an index spot crossing "
                          "your own price level, and the nearest-expiry ATM straddle crossing your level. They work for "
                          "NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX, with up to 30 alerts per account.",
                "blocks": [
                    {"type": "table", "head": ["Alert", "Sent when", "Where to set it"], "rows": [
                        ["Yesterday's high or low", "Index spot crosses the last trading day's high or low",
                         "Settings, one switch per index"],
                        ["My price levels", "Index spot crosses a level you typed", "Settings"],
                        ["My straddle levels", "The nearest-expiry ATM straddle crosses your level",
                         "Settings or the Straddle chart"],
                    ]},
                ],
                "h3": [{
                    "h3": "What does a Samatryx alert message say?",
                    "answer": "Each alert states a fact with the price and the time, for example: NIFTY spot crossed "
                              "yesterday's high of 26,100. Price 26,104 at 10:42 IST. It carries no arrow, no direction "
                              "and no right or wrong mark. The same words arrive in the app, on Telegram and by email.",
                }],
            },
            {
                "h2": "How do I get Samatryx alerts on Telegram?",
                "answer": "Open My Trading, then My limits. Open the Samatryx alert bot in Telegram, send /start, paste "
                          "your chat ID into the Telegram chat ID box and press Link Telegram. For email alerts, save an "
                          "alert email in Settings. Every alert also appears in the app under My Trading, Alerts.",
                "blocks": [
                    {"type": "steps", "items": [
                        "Open My Trading and choose My limits.",
                        "Open the Samatryx alert bot in Telegram and send /start.",
                        "Paste your Telegram chat ID and press Link Telegram.",
                        "In Settings, save an alert email if you also want email alerts.",
                        "Switch on yesterday's high or low, or add your own levels.",
                    ]},
                ],
                "h3": [{
                    "h3": "How often are alerts checked?",
                    "answer": "Samatryx compares each watched price with its previous check once a minute while the "
                              "market is open. A level counts as crossed when the price moves through it or touches it. "
                              "Each alert is sent once per level per day. Alerts pause while the data feed is stopped, "
                              "so none comes from stale prices.",
                }],
            },
            {
                "h2": "What is My Trading in Samatryx?",
                "answer": "My Trading is a planner and a trade diary. Its tabs are Plan a trade, My trades, Coach, "
                          "Alerts, Expiry report and My limits. You type each trade yourself, and Samatryx records it, "
                          "shows its cost and checks it against your own limits. It does not place orders or suggest "
                          "trades.",
                "h3": [{
                    "h3": "What does “Check against my rules” do?",
                    "answer": "It tests a planned trade only against limits you set. It shows what the trade could lose "
                              "at your stop as a share of your trading money against your risk per trade, and your loss "
                              "so far this month against your monthly loss limit. Each line reads Within your limit or "
                              "Over your limit.",
                }],
            },
            {
                "h2": "How do risk per trade and the monthly loss limit work?",
                "answer": "In My limits you enter your trading money, a risk per trade from 0.1% to 5%, a monthly loss "
                          "limit in rupees and your brokerage per order. Samatryx then works out the most a planned "
                          "trade could lose at your own stop and compares it with those numbers. You always type the "
                          "stop yourself.",
                "h3": [{
                    "h3": "What is the daily limit lock?",
                    "answer": "You can set a maximum loss and a maximum number of trades for one day. When either is "
                              "reached, new plans are locked until 09:00 on the next trading day, while exits and "
                              "viewing stay open. The lock is kept on the server. A stricter limit works at once, and a "
                              "looser one from the next trading day.",
                    "blocks": [
                        {"type": "note", "text": "This locks planning in Samatryx only. It does not stop trades at your "
                                                 "broker."},
                    ],
                }],
            },
            {
                "h2": "What does the true cost before a trade show?",
                "answer": "Before you save a planned trade, Samatryx shows the planned loss at your stop, the estimated "
                          "charges, the total, and how many points the price must move just to cover the charges. For "
                          "an option you buy, it also shows the full premium at risk. Saving stays off until this is "
                          "shown.",
                "h3": [{
                    "h3": "Does Samatryx suggest a stop-loss or a target?",
                    "answer": "No. Samatryx never suggests a stop, an entry or a target. The plan form waits until you "
                              "type your own stop price, and the check only compares that plan with your own limits. "
                              "Samatryx Terminal describes the market and its numbers, and every trading decision "
                              "stays yours.",
                }],
            },
        ],
        "faqs": [
            {"q": "Will I get the same alert many times a day?",
             "a": "No. Each alert is sent once per level per day, even if the price crosses that level again later. "
                  "Yesterday's high and yesterday's low count as two separate levels. A new day starts fresh, and your "
                  "saved levels stay in place until you remove them in Settings."},
            {"q": "Do alerts work when the market is closed?",
             "a": "Alerts are checked only while the market is open, so nothing is sent on weekends, holidays or after "
                  "the close. Your sent alerts stay listed in My Trading under Alerts with their date and time, newest "
                  "first, and your saved levels carry over to the next session."},
            {"q": "Does Samatryx place trades for me?",
             "a": "No. Samatryx does not place orders. My Trading records the trades you type and checks them against "
                  "your own limits. The daily limit lock works inside Samatryx only and does not stop trades at your "
                  "broker, so every order you place stays your own decision."},
            {"q": "Can I get alerts on my phone?",
             "a": "Yes. Link Telegram to get alerts in the Telegram app, or save an alert email to get them in your inbox. "
                  "Samatryx also runs in your phone's browser and can be added to your home screen, with every sent "
                  "alert listed in My Trading under Alerts."},
            {"q": "How much do price alerts and My Trading cost?", "a": cost_answer("Price alerts and My Trading")},
            {"q": "Who are price alerts and My Trading for?",
             "a": "They are for Indian index and F&O traders who want plain facts at their own levels and a written "
                  "record of their trades against their own limits. F&O trading is high risk: SEBI's August 2026 study "
                  "found 87.7% of individual traders made net losses in FY26."},
        ],
        "related": ["/tools/straddle-chart/", "/tools/index-analysis/", "/guides/pivot-levels/",
                    "/guides/market-timings-expiry-days/", "/pricing/"],
        "sources": [SEBI_STUDY],
        "updated": UPDATED, "author": AUTHOR, "noindex": False,
    },
]
