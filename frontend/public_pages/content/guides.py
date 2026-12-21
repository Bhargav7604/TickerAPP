"""Guides: one pillar on open interest and the option chain, and five supporting guides (21 Dec 2026).

Facts checked against the code on that date: OI recording in backend/oi_recorder.py (every 3 minutes, two nearest
expiries, kept 14 days), the three PCRs in backend/pcr.py and its tests, straddles in backend/straddle.py and
backend/straddle_recorder.py (every minute, three expiries, ATM from the synthetic future), pivot formulas and labels in
backend/levels.py and backend/test_levels.py, breadth in backend/breadth.py, Market mood and sector money in
frontend/gui/src/boardData.js, the data badge in backend/data_badge.py, closed-market values in backend/last_values.py,
sessions in backend/market_hours.py and backend/market_calendar.py. Exchange rules checked against the SEBI, NSE and BSE
pages in the sources. Wording describes the market and never gives buy or sell advice.
"""

UPDATED = "2026-12-21"
AUTHOR = "Samatryx Terminal team"
PILLAR = "/guides/open-interest-option-chain/"

SEBI_STUDY = {"label": "SEBI press release, 23 Sep 2024: 93% of individual traders lost money in equity F&O, FY22 to FY24",
              "url": "https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-"
                     "individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-"
                     "crores-over-three-years_86906.html"}
SEBI_EXPIRY = {"label": "SEBI circular, 26 May 2025: Final settlement day (expiry day) for equity derivatives contracts",
               "url": "https://www.sebi.gov.in/legal/circulars/may-2025/final-settlement-day-expiry-day-for-equity-derivatives-"
                      "contracts_94189.html"}
SEBI_TIMINGS = {"label": "SEBI circular, 15 Oct 2026: Closing Auction Session, market timings and derivatives settlement",
                "url": "https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1792079571420.pdf"}
NSE_TIMINGS = {"label": "NSE: Market timings", "url": "https://www.nseindia.com/market-data/market-timings"}
NSE_NIFTY_FO = {"label": "NSE: NIFTY 50 futures and options contract specifications",
                "url": "https://www.nseindia.com/static/products-services/equity-derivatives-nifty50"}
NSE_VIX = {"label": "NSE: India VIX", "url": "https://www.nseindia.com/static/products-services/indices-indiavix-index"}
BSE_EXPIRY = {"label": "BSE notice 20250623-59: revised expiry day of index and stock derivatives contracts",
              "url": "https://www.bseindia.com/markets/MarketInfo/DispNewNoticesCirculars.aspx?page=20250623-59"}

EXPIRY_TABLE = {"type": "table", "head": ["Index", "Exchange", "Weekly options", "Monthly options"],
                "rows": [["NIFTY", "NSE", "Every Tuesday", "Last Tuesday of the month"],
                         ["BANKNIFTY", "NSE", "None", "Last Tuesday of the month"],
                         ["FINNIFTY, MIDCPNIFTY", "NSE", "None", "Last Tuesday of the month"],
                         ["SENSEX", "BSE", "Every Thursday", "Last Thursday of the month"]]}

BADGE_TABLE = {"type": "table", "head": ["Data badge", "What it means"],
               "rows": [["Live", "Updated within the last 10 seconds"],
                        ["Late", "More than 10 and up to 60 seconds old"],
                        ["Stopped", "No update for more than 60 seconds during market hours"],
                        ["Closed", "The exchange is closed; the card keeps its last values with their time"]]}


OPEN_INTEREST = {
    "path": PILLAR,
    "kind": "pillar",
    "nav": "OI and option chain",
    "title": "Open interest and option chain guide",
    "description": "How to read open interest, OI change, put–call ratios, max pain and straddles on the NIFTY, BANKNIFTY "
                   "and SENSEX option chain, with worked examples.",
    "intent": "informational",
    "h1": "Open interest and the option chain for NIFTY, BANKNIFTY and SENSEX",
    "lead": "Open interest shows how many option contracts are still open at each strike. This guide explains how to read "
            "it on the NIFTY, BANKNIFTY and SENSEX option chain, with worked examples, the three put–call ratios and links "
            "to deeper guides.",
    "proof": ["OI recorded every 3 minutes during market hours",
              "Option chain opens at ATM ±15 strikes, 31 rows",
              "Three PCRs, each shown with the time measured"],
    "cta": {"label": "See the tools", "href": "/tools/"},
    "summary": "This guide is for traders of Indian index options who want to read open interest without guesswork. It "
               "covers what OI is, how the chain is laid out, OI change and build-up, put–call ratios, max pain, straddles, "
               "levels and expiry days. Samatryx Terminal is a market-analytics web app that describes the market and gives "
               "no buy or sell advice.",
    "sections": [
        {"h2": "What is open interest in options?",
         "answer": "Open interest (OI) is the number of option contracts that are still open at a strike for one expiry. "
                   "It rises when a new buyer and a new seller open a position. It falls when existing positions are "
                   "closed. OI counts positions still held, so it differs from volume, which counts every trade.",
         "blocks": [{"type": "dl", "items": [
             ["Open interest (OI)", "Contracts still open for one strike, one expiry and one side, call or put."],
             ["Volume", "Contracts traded during the day. One contract can change hands many times without changing OI."],
             ["OI change", "Today's OI minus a baseline. Samatryx Terminal uses the previous trading day's closing OI."],
             ["Strike", "The price at which an option can be exercised. NIFTY options are listed at 50-point strike intervals."],
             ["Expiry", "The last trading day of a contract. NIFTY options expire on Tuesdays and SENSEX options on Thursdays."],
         ]}]},
        {"h2": "How is the option chain laid out?",
         "answer": "An option chain lists every strike of one index and one expiry in rows. Calls sit on the left and puts "
                   "on the right, with the strike in the middle. Each side shows the last price, change, open interest "
                   "and OI change. The row nearest the current price is the at-the-money (ATM) strike.",
         "blocks": [{"type": "dl", "items": [
             ["ATM (at the money)", "The strike nearest the current index price."],
             ["ITM (in the money)", "A call below the current price, or a put above it. It has intrinsic value."],
             ["OTM (out of the money)", "A call above the current price, or a put below it. Its price is all time value."],
         ]},
             {"type": "note", "text": "In Samatryx Terminal the chain opens at ATM ±15: the ATM strike and 15 strikes on "
                                      "each side, 31 rows. You can switch to the whole chain at any time."}]},
        {"h2": "How do you read OI change on the option chain?",
         "answer": "OI change shows where positions were added or closed since the last session. A large rise in call OI "
                   "at a strike above the price means many new call positions opened there. A large rise in put OI below "
                   "the price means the same for puts. Read it with the price change, not alone.",
         "blocks": [{"type": "steps", "items": [
             "Pick the index and the expiry you follow, for example NIFTY and the nearest Tuesday expiry.",
             "Find the ATM row, then scan five to ten strikes on each side.",
             "Note the strikes with the largest call OI and the largest put OI.",
             "Check OI change: which strikes added the most positions today?",
             "Use a short window of 3, 6, 15 or 30 minutes, or 1 hour, to see what changed recently.",
         ]}],
         "h3": [
             {"h3": "What do build-up and unwinding labels mean?",
              "answer": "Each label pairs the change in price with the change in open interest. Rising price with rising OI "
                        "is long build-up. Falling price with rising OI is short build-up. Rising price with falling OI is "
                        "short covering. Falling price with falling OI is long unwinding. The labels describe activity; "
                        "they do not predict.",
              "blocks": [{"type": "table", "head": ["Price", "Open interest", "Label"],
                          "rows": [["Up", "Up", "Long build-up"], ["Down", "Up", "Short build-up"],
                                   ["Up", "Down", "Short covering"], ["Down", "Down", "Long unwinding"]]}]},
         ]},
        {"h2": "What does the put–call ratio show?",
         "answer": "The put–call ratio (PCR) divides put open interest by call open interest for one expiry. A PCR above 1 "
                   "means more put positions are open than call positions. Samatryx Terminal shows three versions: all "
                   "strikes, the ATM strike with two strikes each side, and the change in OI since the previous session.",
         "blocks": [{"type": "table", "head": ["PCR", "What it divides", "What it describes"],
                     "rows": [["PCR (all strikes)", "Total put OI ÷ total call OI, every listed strike",
                               "Positioning across the whole expiry"],
                              ["PCR (ATM ±2)", "Put OI ÷ call OI at the ATM strike and two strikes each side",
                               "Positions near the current price"],
                              ["PCR (change in OI)", "Change in put OI ÷ change in call OI since the previous trading day",
                               "What was added today"]]},
                    {"type": "note", "text": "The put–call ratio guide works all three out by hand from one NIFTY chain."}]},
        {"h2": "What is max pain on the option chain?",
         "answer": "Max pain is the strike at which all open options of one expiry would be worth the least in total if "
                   "the index settled there. Some traders watch it near expiry. It is a calculation from current open "
                   "interest, not a target, and the index can settle far from it. Samatryx Terminal shows it with the chain.",
         "blocks": [{"type": "steps", "items": [
             "For each strike, assume the index settles exactly there.",
             "Add up what every call and put of that expiry would be worth at that settlement.",
             "The strike with the smallest total is max pain.",
             "It moves during the day as open interest changes.",
         ]}]},
        {"h2": "What does the ATM straddle price tell you?",
         "answer": "The ATM straddle is the price of the at-the-money call plus the at-the-money put of one expiry. Traders "
                   "read it as a rough guide to the move the options market is pricing in by expiry. It shrinks as time "
                   "passes and grows when uncertainty rises. It is a price, not a forecast.",
         "blocks": [{"type": "p", "text": "Samatryx Terminal records the ATM straddle every minute for NIFTY, BANKNIFTY, "
                                          "FINNIFTY, MIDCPNIFTY, SENSEX and BANKEX, three expiries each. The straddle "
                                          "guide shows how to turn the price into an expected move."}]},
        {"h2": "How do pivot levels and VWAP fit with open interest?",
         "answer": "Open interest shows where option positions sit. Pivot levels show reference prices from the previous "
                   "session's high, low and close. VWAP shows the day's average traded price, weighted by volume. Traders "
                   "often look for places where these agree, such as a heavy put OI strike near S1. Agreement describes "
                   "the map; it is not a forecast.",
         "blocks": [{"type": "list", "items": [
             "Pivot levels guide: P, R1–R3, S1–S3 and labels such as Between S1 and R1.",
             "VWAP and market breadth guide: VWAP, advance–decline counts and the Market mood score.",
         ]}]},
        {"h2": "When do NIFTY, BANKNIFTY and SENSEX options expire?",
         "answer": "NIFTY weekly options expire every Tuesday and monthly options on the last Tuesday of the month. "
                   "BANKNIFTY has monthly options only, expiring on the last Tuesday. SENSEX weekly options expire every "
                   "Thursday, with monthly options on the last Thursday. If the day is a trading holiday, expiry moves to "
                   "the previous trading day.",
         "blocks": [EXPIRY_TABLE,
                    {"type": "note", "text": "Next monthly expiries: NSE on Tuesday 29 Dec 2026, SENSEX on Thursday 31 Dec "
                                             "2026. NSE's January 2027 monthly expiry is Monday 25 Jan 2027, because 26 Jan "
                                             "is Republic Day. The market timings guide lists more dates."}]},
        {"h2": "How often does open interest update?",
         "answer": "Exchanges update open interest during the trading day. Samatryx Terminal records the NIFTY, "
                   "BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX chains every three minutes for the two nearest expiries, "
                   "so you can see how OI built up through the session. Every card shows a data badge and the time of "
                   "its last update.",
         "blocks": [BADGE_TABLE,
                    {"type": "note", "text": "A card that updates every 3 minutes, such as recorded OI, shows Late after "
                                             "one missed update and Stopped after two."}]},
        {"h2": "What can open interest not tell you?",
         "answer": "Open interest does not say who bought and who sold, or why. A big call OI strike may be hedges, spreads "
                   "or fresh bets. OI can shift fast near expiry. It describes positions; it does not forecast price. SEBI "
                   "found that 93% of individual F&O traders lost money between FY22 and FY24.",
         "blocks": [{"type": "list", "items": [
             "Every open contract has a buyer and a seller, so OI alone is neither bullish nor bearish.",
             "Hedged positions look the same as directional ones.",
             "Recorded OI is taken at intervals, so very fast moves between records are not seen.",
             "On expiry day OI falls as positions are closed or settle.",
         ]}]},
        {"h2": "How do you read OI in Samatryx Terminal step by step?",
         "answer": "Open Options, then Option chain. Pick the index and expiry; the chain opens at ATM ±15 with the three "
                   "PCRs and their time. Check the largest OI strikes, the OI change window and the build-up labels. Then "
                   "open OI Analysis for the OI trend through the day and Straddle Chart for the ATM straddle.",
         "blocks": [{"type": "steps", "items": [
             "Open Options › Option chain and choose NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY or SENSEX.",
             "Choose the expiry. The chain opens at the ATM strike with 15 strikes on each side.",
             "Read the three PCRs at the top, each with its expiry and the time measured.",
             "Set the OI change window: 3, 6, 15 or 30 minutes, or 1 hour.",
             "Open OI Analysis to see how open interest built up through the day.",
             "Check the data badge. Closed means you are looking at the last values from the close, with their time.",
         ]}]},
    ],
    "faqs": [
        {"q": "Is rising open interest bullish or bearish?",
         "a": "Neither on its own. Every open contract has a buyer and a seller, so rising OI only says more positions are "
              "open. Read it with the price: rising price with rising OI is long build-up, falling price with rising OI is "
              "short build-up. Even then it describes activity and does not predict the next move."},
        {"q": "What is the difference between open interest and volume?",
         "a": "Volume counts every contract traded during the day. Open interest counts contracts still open at a moment. "
              "When a trade closes positions on both sides, volume rises but OI falls. When one side opens and the other "
              "closes, volume rises and OI stays the same. So high volume with little OI change means positions changed hands."},
        {"q": "Why is OI change measured from the previous day's close?",
         "a": "The previous trading day's closing OI is a fixed baseline, so every strike is compared with the same moment. "
              "Samatryx Terminal takes it from the last record of the previous session, then also shows short windows of 3, "
              "6, 15 or 30 minutes, or 1 hour, for recent changes."},
        {"q": "Does Samatryx Terminal tell me which option to trade?",
         "a": "No. Samatryx Terminal describes the market: open interest, put–call ratios, straddles, levels and breadth, "
              "each with its time. It gives no buy or sell advice, no entries, targets or stop-losses. F&O trading is high "
              "risk, and most individual traders lose money, so decisions and position sizes stay yours."},
        {"q": "What does the option chain show when the market is closed?",
         "a": "It shows the last values from the close, never zeros or an empty screen. Each card keeps its last price and "
              "open interest with the time they were recorded, and the data badge reads Closed. On weekends and holidays you "
              "see the last completed session until the next session starts at 09:15."},
    ],
    "related": ["/guides/put-call-ratio/", "/guides/straddle-price-expected-move/", "/guides/pivot-levels/",
                "/guides/vwap-market-breadth/", "/guides/market-timings-expiry-days/", "/tools/option-chain/",
                "/tools/straddle-chart/", "/tools/dashboard/", "/tools/index-analysis/",
                "/compare/broker-option-chain-vs-samatryx/", "/compare/best-option-analytics-tool/"],
    "sources": [NSE_NIFTY_FO, SEBI_EXPIRY, NSE_TIMINGS, SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


PUT_CALL_RATIO = {
    "path": "/guides/put-call-ratio/",
    "kind": "guide",
    "nav": "Put–call ratio",
    "title": "Put–call ratio (PCR) explained",
    "description": "What the put–call ratio means, how PCR (all strikes), PCR (ATM ±2) and PCR (change in OI) differ, a "
                   "NIFTY example worked by hand, and what PCR cannot tell you.",
    "intent": "informational",
    "h1": "Put–call ratio: all strikes, ATM ±2 and change in OI",
    "lead": "The put–call ratio compares put open interest with call open interest for one expiry. This guide explains the "
            "three PCR figures in Samatryx Terminal, works one NIFTY example by hand, and sets out what PCR cannot tell you.",
    "proof": ["Three PCRs from one saved whole-chain record",
              "Every PCR shows its expiry and the time measured",
              "Change in OI compared with the previous session's last record"],
    "cta": {"label": "See the option chain tool", "href": "/tools/option-chain/"},
    "summary": "This guide is for index option traders who see a put–call ratio and want to know what it measures. It "
               "explains PCR (all strikes), PCR (ATM ±2) and PCR (change in OI), works a NIFTY example by hand and lists "
               "the limits. Samatryx Terminal shows all three PCRs with their time, without buy or sell advice.",
    "sections": [
        {"h2": "What is the put–call ratio?",
         "answer": "The put–call ratio (PCR) is total put open interest divided by total call open interest for one index "
                   "and one expiry. A PCR of 1.20 means 1.2 put contracts are open for every call contract. It summarises "
                   "positioning in one number, but it hides where along the chain those positions sit.",
         "blocks": [{"type": "dl", "items": [
             ["Put OI", "Open put contracts at a strike, or across strikes, for one expiry."],
             ["Call OI", "Open call contracts at a strike, or across strikes, for one expiry."],
             ["PCR above 1", "More put positions are open than call positions."],
             ["PCR below 1", "More call positions are open than put positions."],
         ]}]},
        {"h2": "How is PCR (all strikes) calculated?",
         "answer": "Add the open interest of every listed put of one expiry, add the open interest of every listed call, "
                   "and divide the first total by the second. Samatryx Terminal shows this figure only when every listed "
                   "strike has a quote. If even one quote is missing, it shows Not available rather than a partial number.",
         "blocks": [{"type": "steps", "items": [
             "Pick one index and one expiry, for example NIFTY 29 Dec 2026.",
             "Add the put OI of every listed strike.",
             "Add the call OI of every listed strike.",
             "Divide total put OI by total call OI and round to two decimals.",
         ]}]},
        {"h2": "What is PCR (ATM ±2) and why use it?",
         "answer": "PCR (ATM ±2) uses only five strikes: the at-the-money strike and two strikes on each side. It divides "
                   "their put OI by their call OI. Far strikes can carry large, old positions that rarely trade. Looking "
                   "near the price shows how positions are balanced where the index trades now.",
         "blocks": [{"type": "p", "text": "For NIFTY, with 50-point strikes and the index at 26,040, the ATM strike is "
                                          "26,050, so the five strikes are 25,950, 26,000, 26,050, 26,100 and 26,150."}]},
        {"h2": "What does PCR (change in OI) show?",
         "answer": "PCR (change in OI) divides today's change in put OI by today's change in call OI. The baseline is the "
                   "previous trading day's last record for the same expiry. It shows which side added more positions "
                   "today. If either change is zero or negative, Samatryx Terminal shows Not available, because the ratio "
                   "would mislead.",
         "blocks": [{"type": "note", "text": "Why falls are not divided: if call OI fell while put OI rose, the ratio would "
                                             "be a negative number with no plain meaning. Not available is more honest."}]},
        {"h2": "How do the three PCRs compare in a worked example?",
         "answer": "Take a NIFTY chain of seven strikes from 25,900 to 26,200 with the index at 26,040. Total put OI is "
                   "3,600 and total call OI is 2,800. The previous session ended at 3,000 puts and 2,400 calls. The tables "
                   "work out all three PCRs by hand from these numbers.",
         "blocks": [{"type": "table", "head": ["Strike", "Call OI", "Put OI"],
                     "rows": [["25,900", "100", "900"], ["25,950", "200", "800"], ["26,000", "300", "700"],
                              ["26,050 (ATM)", "400", "600"], ["26,100", "500", "300"], ["26,150", "600", "200"],
                              ["26,200", "700", "100"], ["Total", "2,800", "3,600"]]},
                    {"type": "table", "head": ["PCR", "Working", "Result"],
                     "rows": [["PCR (all strikes)", "3,600 ÷ 2,800", "1.29"],
                              ["PCR (ATM ±2)", "2,600 ÷ 2,000, strikes 25,950 to 26,150", "1.30"],
                              ["PCR (change in OI)", "(3,600 − 3,000) ÷ (2,800 − 2,400) = 600 ÷ 400", "1.50"]]},
                    {"type": "note", "text": "These are the numbers the product's own tests use to check the calculation. "
                                             "They illustrate the method; they are not market data."}]},
        {"h2": "How do traders read a PCR above or below 1?",
         "answer": "There is no fixed reading. Option sellers often write puts below the price and calls above it, so a "
                   "high PCR can mean heavy put writing. Others treat very high or very low values as crowded positioning. "
                   "Because both readings exist, PCR describes positioning; it does not say what the index will do.",
         "blocks": [{"type": "table", "head": ["What you see", "What it describes"],
                     "rows": [["PCR (all strikes) above 1", "More put positions than call positions across the expiry"],
                              ["PCR (all strikes) below 1", "More call positions than put positions across the expiry"],
                              ["PCR (ATM ±2) far from PCR (all strikes)", "Positions near the price differ from the expiry as a whole"],
                              ["PCR (change in OI) above 1", "Today, more put positions were added than call positions"]]}]},
        {"h2": "What are the limits of the put–call ratio?",
         "answer": "PCR counts contracts, not money or intent. It cannot tell hedges from fresh positions, buyers from "
                   "sellers, or a weekly expiry from a monthly one unless you pick the expiry. It changes quickly near "
                   "expiry as positions close. Read it as one description of the chain, next to price, OI by strike and "
                   "the straddle.",
         "blocks": [{"type": "list", "items": [
             "Every open contract has a buyer and a seller; PCR cannot say which side is stronger.",
             "Index PCR mixes hedges with directional positions.",
             "Far strikes with old positions can dominate PCR (all strikes).",
             "SEBI's study found 93% of individual F&O traders lost money between FY22 and FY24; no ratio removes that risk.",
         ]}]},
        {"h2": "Where does Samatryx Terminal show the PCR?",
         "answer": "The option chain shows all three PCRs for the expiry you pick, with the time of the record. The "
                   "Dashboard's Market mood uses NIFTY PCR (all strikes) as one of four inputs. All pages read the same "
                   "saved whole-chain record, so the numbers match everywhere. OI is recorded every three minutes in "
                   "market hours."},
    ],
    "faqs": [
        {"q": "What is a normal PCR for NIFTY?",
         "a": "There is no official normal value. PCR depends on the expiry, the days left and how many hedges are open. "
              "Compare today's figure with the same expiry earlier in the day or with recent sessions, rather than with a "
              "fixed number. Samatryx Terminal shows each PCR with its time, so comparisons stay fair."},
        {"q": "Why does PCR (change in OI) show Not available?",
         "a": "It shows Not available when either the put OI change or the call OI change since the previous session is "
              "zero or negative. Dividing by a fall, or by zero, gives a number with no plain meaning. Early in the session, "
              "before positions build, this can happen. The other two PCRs still show."},
        {"q": "Is the PCR different for each expiry?",
         "a": "Yes. Each expiry has its own open interest, so each has its own PCR. A weekly NIFTY expiry and the monthly "
              "expiry can show very different ratios on the same day. Samatryx Terminal always names the expiry next to the "
              "three PCRs, so you know which contracts the figure covers."},
        {"q": "Which indices have a PCR in Samatryx Terminal?",
         "a": "The option chain shows the three PCRs for NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY and SENSEX. NIFTY options "
              "have weekly and monthly expiries; BANKNIFTY, FINNIFTY and MIDCPNIFTY have monthly expiries; SENSEX has weekly "
              "and monthly expiries on BSE. Pick the index and the expiry, and the PCRs follow."},
    ],
    "related": [PILLAR, "/tools/option-chain/", "/tools/dashboard/"],
    "sources": [NSE_NIFTY_FO, SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


STRADDLE = {
    "path": "/guides/straddle-price-expected-move/",
    "kind": "guide",
    "nav": "Straddle price",
    "title": "ATM straddle price and expected move",
    "description": "How the ATM straddle price relates to the expected move for NIFTY, BANKNIFTY and SENSEX, how it decays "
                   "into expiry, with worked examples and limits.",
    "intent": "informational",
    "h1": "ATM straddle price: what it says about the expected move",
    "lead": "The ATM straddle is the at-the-money call plus put. Its price is a quick read of the move the options market "
            "is pricing in by expiry. This guide shows how to read it, how it decays, and what it cannot tell you.",
    "proof": ["ATM straddle recorded every minute in market hours",
              "Six indices, three nearest expiries each",
              "ATM chosen from the synthetic future, not raw spot"],
    "cta": {"label": "See the straddle chart tool", "href": "/tools/straddle-chart/"},
    "summary": "This guide is for traders who follow index option premiums around expiry. It explains the ATM straddle, how "
               "it relates to the expected move and India VIX, why it decays into expiry, and what strangles add. Samatryx "
               "Terminal records straddles every minute for six indices and three expiries each, and gives no buy or sell advice.",
    "sections": [
        {"h2": "What is an ATM straddle?",
         "answer": "An ATM straddle is one at-the-money call and one at-the-money put of the same strike and expiry. Its "
                   "price is the two premiums added together. If NIFTY's 26,000 call trades at ₹120 and the 26,000 put at "
                   "₹110, the straddle price is ₹230. That figure is what this guide reads.",
         "blocks": [{"type": "note", "text": "The numbers in this guide are worked examples, not market data."}]},
        {"h2": "How does Samatryx Terminal pick the ATM strike?",
         "answer": "It picks the strike nearest the synthetic future, not the raw spot price. The synthetic future is the "
                   "strike plus the call price minus the put price at the strike nearest spot. This keeps the ATM row "
                   "correct when futures trade at a premium or discount to spot.",
         "blocks": [{"type": "steps", "items": [
             "Find the strike nearest the spot price.",
             "Add that strike's call price and subtract its put price: this is the synthetic future.",
             "Pick the listed strike nearest the synthetic future as ATM.",
             "Add that strike's call and put prices to get the straddle.",
         ]}]},
        {"h2": "What does the straddle price say about the expected move?",
         "answer": "At expiry, the straddle pays back its cost only if the index moves more than the straddle price from "
                   "the strike. So traders read the price as the size of move the market is pricing in by expiry. A ₹230 "
                   "NIFTY straddle at 26,000 points to about 230 points, or 0.9%, either way.",
         "blocks": [{"type": "steps", "items": [
             "Read the ATM straddle price, for example ₹230 at the 26,000 strike.",
             "Upper break-even at expiry: 26,000 + 230 = 26,230.",
             "Lower break-even at expiry: 26,000 − 230 = 25,770.",
             "As a share of the index: 230 ÷ 26,000 ≈ 0.88%.",
         ]},
             {"type": "note", "text": "This is a rough reading of option prices. The index can move far more, or far less, "
                                      "than the straddle implies."}]},
        {"h2": "How does India VIX relate to the expected move?",
         "answer": "India VIX is NSE's measure of expected NIFTY volatility over the next 30 calendar days, as an annual "
                   "percentage. To scale it to a shorter period, multiply by the square root of days divided by 365. With "
                   "NIFTY at 26,000 and VIX at 13, a one-day move of one standard deviation is about 177 points.",
         "blocks": [{"type": "table", "head": ["Step", "Working", "Result"],
                     "rows": [["Annual volatility", "India VIX 13 means 13% a year", "0.13"],
                              ["One day", "0.13 × √(1 ÷ 365)", "about 0.68%"],
                              ["In points", "26,000 × 0.68%", "about 177 points"],
                              ["Seven calendar days", "26,000 × 0.13 × √(7 ÷ 365)", "about 468 points"]]},
                    {"type": "note", "text": "Samatryx Terminal records India VIX with every straddle minute, so you can "
                                             "see both on one chart."}]},
        {"h2": "Why does the straddle price fall into expiry?",
         "answer": "Most of an ATM option's price is time value, and time value shrinks as expiry nears. The fall speeds "
                   "up in the last few sessions, and on expiry day the straddle can lose much of its value within hours if "
                   "the index stays near the strike. A big move or rising volatility can push it up instead.",
         "blocks": [{"type": "table", "head": ["What changes", "Effect on the ATM straddle"],
                     "rows": [["Time passes and the index stays near the strike", "Falls (time decay)"],
                              ["The index moves far from the strike", "Rises: one leg gains more than the other loses"],
                              ["Expected volatility rises (India VIX up)", "Rises"],
                              ["Expected volatility falls", "Falls"],
                              ["Last hours of expiry day", "Time value runs out; the price moves towards the gap between "
                                                           "the index and the strike"]]}]},
        {"h2": "What are straddle VWAP and the average straddle?",
         "answer": "Straddle VWAP adds the ATM call's and the ATM put's average traded prices for the day. The average "
                   "straddle is the running average of the straddle line since 09:15. Both are reference lines. A straddle "
                   "above them is priced higher than where it mostly traded today; below them, lower.",
         "blocks": [{"type": "dl", "items": [
             ["ATM Straddle", "The live ATM call plus put, one point a minute."],
             ["ATM Shift", "Marks the moments the ATM strike changed as the index moved."],
             ["Avg Straddle", "Running average of the straddle since the open."],
             ["VWAP", "ATM call average traded price plus ATM put average traded price."],
         ]}]},
        {"h2": "What do strangles from OTM 1 to OTM 7 add?",
         "answer": "A strangle pairs a call above the ATM strike with a put the same number of strikes below it. OTM 1 is "
                   "one strike out; OTM 7 is seven strikes out. Strangles cost less than the straddle and show how far-out "
                   "premiums behave. ITM 1 uses the call one strike below and the put one strike above.",
         "blocks": [{"type": "table", "head": ["Line (ATM 26,000)", "Call strike", "Put strike"],
                     "rows": [["ATM", "26,000", "26,000"], ["OTM 1", "26,050", "25,950"], ["OTM 3", "26,150", "25,850"],
                              ["OTM 7", "26,350", "25,650"], ["ITM 1", "25,950", "26,050"]]}]},
        {"h2": "What can the straddle price not tell you?",
         "answer": "The straddle price says how big a move options are pricing, not which way the index will go or whether "
                   "the move will happen. Last traded prices on thin, far expiries can be stale, so their straddle can "
                   "mislead. It is a description of premiums, never a signal to trade.",
         "blocks": [{"type": "list", "items": [
             "Direction: the straddle reads the same whether the index rises or falls.",
             "Timing: it prices the move by expiry, not by the end of the day.",
             "Events: results, policy or global news can move the index well beyond it.",
             "Risk: SEBI's study found 93% of individual F&O traders lost money between FY22 and FY24.",
         ]}]},
    ],
    "faqs": [
        {"q": "Is the straddle price a forecast of where the index will close?",
         "a": "No. It is the price of two options, which reflects how large a move buyers and sellers expect by expiry. The "
              "index can close far beyond the break-evens or right at the strike. Treat it as a description of option "
              "premiums at that minute, shown with its time in Samatryx Terminal."},
        {"q": "Why does the straddle rise on some days even as expiry nears?",
         "a": "Time decay pulls the straddle down, but two things push it up. A large index move makes one leg gain more "
              "than the other loses. Rising uncertainty, often seen as India VIX going up, lifts both legs. When those "
              "forces are stronger than decay, the straddle rises during the session."},
        {"q": "Which indices and expiries does Samatryx Terminal record?",
         "a": "The straddle chart records NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX and BANKEX every minute during "
              "market hours, for the three nearest expiries of each. It also records spot, the synthetic future and India "
              "VIX. Recorded minutes are kept for 14 days, so you can look back over recent sessions."},
        {"q": "Can I get an alert when the straddle crosses a level?",
         "a": "Yes. In price alerts you can set a level for the ATM straddle. When it crosses, Samatryx Terminal sends one "
              "plain message in the app, on Telegram and by email, once per level per day. The message states the fact and "
              "the time; it does not say what to do next."},
    ],
    "related": [PILLAR, "/tools/straddle-chart/", "/tools/price-alerts/"],
    "sources": [NSE_VIX, NSE_NIFTY_FO, SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


PIVOTS = {
    "path": "/guides/pivot-levels/",
    "kind": "guide",
    "nav": "Pivot levels",
    "title": "Pivot levels: P, R1–R3 and S1–S3",
    "description": "How pivot levels P, R1–R3 and S1–S3 come from the previous session's high, low and close, with a NIFTY "
                   "example, CPR, Camarilla and the limits.",
    "intent": "informational",
    "h1": "Pivot levels from the previous session's high, low and close",
    "lead": "Pivot levels are reference prices worked out from one completed session's high, low and close. This guide "
            "gives the exact formulas Samatryx Terminal uses, a NIFTY example worked by hand, and what labels such as "
            "Between S1 and R1 mean.",
    "proof": ["Levels from the last completed session's spot high, low, close",
              "Weekends and holidays skipped by one market calendar",
              "Shows Levels not available when the data fails a check"],
    "cta": {"label": "See the index analysis tool", "href": "/tools/index-analysis/"},
    "summary": "This guide is for index traders who use pivot levels as a daily map. It shows how P, R1 to R3 and S1 to S3 "
               "come from one session's high, low and close, works a NIFTY example, and explains CPR, Camarilla and the "
               "level labels. Samatryx Terminal shows these levels and gives no buy or sell advice.",
    "sections": [
        {"h2": "What are pivot levels?",
         "answer": "Pivot levels are reference prices calculated from one completed session's high, low and close. The "
                   "pivot point P is the average of the three. Three resistance levels, R1 to R3, sit above it and three "
                   "support levels, S1 to S3, sit below. Traders use them as a map of where price stands today.",
         "blocks": [{"type": "dl", "items": [
             ["P (pivot)", "(High + Low + Close) ÷ 3"],
             ["R1, R2, R3", "Resistance levels above P"],
             ["S1, S2, S3", "Support levels below P"],
             ["Range", "High − Low of the same session"],
         ]}]},
        {"h2": "How are P, R1–R3 and S1–S3 calculated?",
         "answer": "Start with P = (H + L + C) ÷ 3, using the previous session's high, low and close. Then R1 = 2P − L and "
                   "S1 = 2P − H. R2 = P + (H − L) and S2 = P − (H − L). R3 = H + 2(P − L) and S3 = L − 2(H − P). These "
                   "are the classic floor-trader formulas.",
         "blocks": [{"type": "table", "head": ["Level", "Formula"],
                     "rows": [["R3", "H + 2 × (P − L)"], ["R2", "P + (H − L)"], ["R1", "2 × P − L"],
                              ["P", "(H + L + C) ÷ 3"], ["S1", "2 × P − H"], ["S2", "P − (H − L)"],
                              ["S3", "L − 2 × (H − P)"]]}]},
        {"h2": "What is a worked example with NIFTY numbers?",
         "answer": "Take a session with high 26,100, low 25,900 and close 26,050. P = (26,100 + 25,900 + 26,050) ÷ 3 = "
                   "26,016.67. The range is 200 points. That gives R1 26,133.33, R2 26,216.67, R3 26,333.33, S1 25,933.33, "
                   "S2 25,816.67 and S3 25,733.33. These are the figures the product's own tests check.",
         "blocks": [{"type": "table", "head": ["Level", "Working", "Value"],
                     "rows": [["R3", "26,100 + 2 × (26,016.67 − 25,900)", "26,333.33"],
                              ["R2", "26,016.67 + 200", "26,216.67"],
                              ["R1", "2 × 26,016.67 − 25,900", "26,133.33"],
                              ["P", "(26,100 + 25,900 + 26,050) ÷ 3", "26,016.67"],
                              ["S1", "2 × 26,016.67 − 26,100", "25,933.33"],
                              ["S2", "26,016.67 − 200", "25,816.67"],
                              ["S3", "25,900 − 2 × (26,100 − 26,016.67)", "25,733.33"]]},
                    {"type": "note", "text": "Example numbers to show the method, not a real session."}]},
        {"h2": "What does “Between S1 and R1” mean?",
         "answer": "It means the price is above S1 and below R1, so it has not crossed any resistance or broken any "
                   "support. Samatryx Terminal names the highest resistance crossed, such as Above R2, or the lowest "
                   "support broken, such as Below S2. Otherwise the label reads Between S1 and R1. The label describes "
                   "position only.",
         "blocks": [{"type": "table", "head": ["Price, with the example levels", "Label"],
                     "rows": [["26,400", "Above R3"], ["26,220", "Above R2"], ["26,050", "Between S1 and R1"],
                              ["25,920", "Below S1"], ["25,800", "Below S2"]]}]},
        {"h2": "What are CPR and Camarilla levels?",
         "answer": "The central pivot range (CPR) is a band around P. Its two lines are (H + L) ÷ 2 and 2P minus that "
                   "value. Camarilla levels sit around the close: H3 and L3 are the close plus or minus 1.1 × range ÷ 4, "
                   "and H4 and L4 use ÷ 2. Samatryx Terminal shows both next to the classic pivots.",
         "blocks": [{"type": "table", "head": ["Level", "Formula", "Example value"],
                     "rows": [["TC, top of CPR", "Higher of (H + L) ÷ 2 and 2P − (H + L) ÷ 2", "26,033.33"],
                              ["BC, bottom of CPR", "Lower of the two", "26,000"],
                              ["H4", "C + 1.1 × (H − L) ÷ 2", "26,160"],
                              ["H3", "C + 1.1 × (H − L) ÷ 4", "26,105"],
                              ["L3", "C − 1.1 × (H − L) ÷ 4", "25,995"],
                              ["L4", "C − 1.1 × (H − L) ÷ 2", "25,940"]]},
                    {"type": "note", "text": "The Levels page also shows CPR width as a share of P: below 0.25% is labelled "
                                             "narrow and above 0.6% wide. In the example, 33.33 ÷ 26,016.67 ≈ 0.13%."}]},
        {"h2": "Which session's high, low and close are used?",
         "answer": "The last completed trading session's spot index high, low and close. After each close the values are "
                   "saved from 15:40, once the index close is final. Weekends and holidays are skipped, so on Monday 28 Dec "
                   "2026 the levels come from Thursday 24 Dec 2026, because 25 Dec is Christmas.",
         "blocks": [{"type": "table", "head": ["When you look", "Levels come from"],
                     "rows": [["Monday 21 Dec 2026, 11:00", "Friday 18 Dec 2026"],
                              ["Monday 21 Dec 2026, after the close is saved", "Monday 21 Dec 2026"],
                              ["Monday 28 Dec 2026, during the session", "Thursday 24 Dec 2026, as 25 Dec is a holiday"]]},
                    {"type": "note", "text": "Each saved session must pass the check low ≤ close ≤ high. If it fails, the "
                                             "page shows Levels not available instead of wrong numbers."}]},
        {"h2": "What can pivot levels not tell you?",
         "answer": "Pivot levels are arithmetic on yesterday's prices. They do not know about news, open interest or "
                   "today's flows, and price can move through several levels in one session. A level is a reference point, "
                   "not a target or a stop. Read them with live price, OI and VWAP, each with its time."},
        {"h2": "Where does Samatryx Terminal show pivot levels?",
         "answer": "Open Indices, then Levels and session phases. Each index card shows P, R1 to R3, S1 to S3, the CPR and "
                   "Camarilla lines, a marker for the live price and the level label. Price alerts can also tell you when "
                   "NIFTY or another index crosses yesterday's high or low."},
    ],
    "faqs": [
        {"q": "Are pivot levels worked out from futures or spot?",
         "a": "Samatryx Terminal uses the spot index: the high, low and close of NIFTY 50, NIFTY BANK, SENSEX and the other "
              "indices from the day candle. Futures trade at a premium or discount to spot, so futures-based pivots would "
              "sit at different prices. Using spot keeps the levels the same on every page."},
        {"q": "Why does the page say Levels not available?",
         "a": "Every saved session must pass one check: the low must be at or below the close, and the close at or below "
              "the high. If the data fails that check, or the session's values are missing, the page shows Levels not "
              "available instead of wrong numbers, and our team is notified to fix it."},
        {"q": "When do the new day's levels appear?",
         "a": "The index close is final a few minutes after 15:30, so Samatryx Terminal saves the session's high, low and "
              "close from 15:40 and refreshes them until 16:30. Until the save, the page keeps the previous trading day's "
              "levels. On weekends and holidays the last completed session's levels stay in place."},
        {"q": "Are pivot levels different on expiry day?",
         "a": "No. The formulas use only the previous session's high, low and close, so expiry day gets levels the same way "
              "as any other day. What changes on expiry day is the options market: premiums lose time value fast and open "
              "interest shifts. Read the levels with the straddle and OI for that day."},
    ],
    "related": [PILLAR, "/tools/index-analysis/", "/tools/price-alerts/"],
    "sources": [NSE_TIMINGS, SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


VWAP_BREADTH = {
    "path": "/guides/vwap-market-breadth/",
    "kind": "guide",
    "nav": "VWAP and breadth",
    "title": "VWAP, market breadth and market mood",
    "description": "What VWAP and advance–decline breadth show, how sector money is scored, and how the Market mood score "
                   "combines breadth, India VIX, PCR and sectors.",
    "intent": "informational",
    "h1": "VWAP, advance–decline breadth and the Market mood score",
    "lead": "VWAP shows the day's average traded price. Breadth counts how many stocks are up or down. This guide explains "
            "both, how Samatryx Terminal scores sector money, and exactly what goes into the Market mood score.",
    "proof": ["Breadth across NIFTY 500 plus every F&O stock",
              "Market mood: breadth, India VIX, PCR and sector money",
              "Global cues shown alongside but never scored"],
    "cta": {"label": "See the dashboard tool", "href": "/tools/dashboard/"},
    "summary": "This guide is for traders who want to read the whole market before an index. It explains VWAP, "
               "advance–decline breadth, the sector money score and the four inputs of the Market mood score, with their "
               "weights. Samatryx Terminal shows these on its Dashboard, describes the market and gives no buy or sell advice.",
    "sections": [
        {"h2": "What is VWAP?",
         "answer": "VWAP, the volume-weighted average price, is the average price of every trade in the session, weighted "
                   "by how many shares traded at each price. It starts fresh at 09:15 each day. For each stock, Samatryx "
                   "Terminal uses the exchange's average traded price for the day, which is the stock's VWAP.",
         "blocks": [{"type": "steps", "items": [
             "For each trade, multiply price by quantity.",
             "Add these values from 09:15 to now.",
             "Divide by the total quantity traded.",
             "The result is VWAP; it updates with every trade.",
         ]}]},
        {"h2": "Why do traders compare price with VWAP?",
         "answer": "VWAP is where most of the day's money changed hands. A price above VWAP means recent trades are higher "
                   "than the day's average, and below means lower. The scanner marks a stock up when it is more than 0.05% "
                   "above VWAP and down when more than 0.05% below. This describes position; it is not advice.",
         "blocks": [{"type": "table", "head": ["Price against VWAP", "Scanner check"],
                     "rows": [["More than 0.05% above", "Up"], ["Within 0.05%", "Neutral"],
                              ["More than 0.05% below", "Down"]]},
                    {"type": "note", "text": "VWAP is one of the scanner's 13 checks, with EMA 9/21, Supertrend, RSI 14, "
                                             "MACD, opening range, CPR, previous-day high and low, volume, OI build-up, "
                                             "relative strength, day range and sector flow."}]},
        {"h2": "What is advance–decline breadth?",
         "answer": "Breadth counts how many stocks are up and how many are down. Samatryx Terminal calls a stock up when "
                   "its last price is above yesterday's close, down when below, and unchanged when equal. Stocks with no "
                   "price are counted as not available, never dropped, so the four counts always add up to the total.",
         "blocks": [{"type": "dl", "items": [
             ["Universe", "NIFTY 500 plus every F&O stock"],
             ["Groups", "All, Sensex 30, Nifty 50, Nifty 500, F&O, cash only, and large, mid and small cap"],
             ["Breadth in Market mood", "(advancing − declining) ÷ (advancing + declining) × 100"],
         ]}]},
        {"h2": "How is sector money scored?",
         "answer": "Each sector gets a score from four parts: the signed value traded across its stocks, the same flow in "
                   "the last 30 minutes, the share of its stocks trading above VWAP, and the balance of futures build-up. "
                   "Scores of 35 and above read Smart money in; 15 and above, Accumulating.",
         "blocks": [{"type": "table", "head": ["Part", "Weight in the sector score"],
                     "rows": [["Signed value traded (flow)", "35"], ["Flow in the last 30 minutes", "20"],
                              ["Share of stocks above VWAP", "40"], ["Futures build-up balance, F&O stocks", "15"]]},
                    {"type": "note", "text": "The weighted parts are divided by 0.9. Tags: 35 or more Smart money in, 15 or "
                                             "more Accumulating, −15 or less Distributing, −35 or less Smart money out, "
                                             "otherwise Neutral."}]},
        {"h2": "How is the Market mood score worked out?",
         "answer": "Market mood combines four inputs, each scaled to between −100 and +100: breadth, the day's change in "
                   "India VIX, NIFTY PCR (all strikes) and sector money. Breadth carries 43.75% of the weight and the other "
                   "three 18.75% each. The weighted average is the score, shown out of ±100.",
         "blocks": [{"type": "table", "head": ["Input", "How it is scaled", "Weight"],
                     "rows": [["Breadth", "(advancing − declining) ÷ (advancing + declining) × 100", "43.75%"],
                              ["India VIX", "−8 × the day's % change in India VIX", "18.75%"],
                              ["NIFTY PCR (all strikes)", "(PCR − 1) × 120", "18.75%"],
                              ["Sector money", "(sectors in − sectors out) ÷ all sectors × 100", "18.75%"]]},
                    {"type": "note", "text": "Each input is capped at ±100. If an input is not available, it is left out "
                                             "and the others are re-weighted. A sector counts as in at a score of 15 or "
                                             "more, and out at −15 or less."}]},
        {"h2": "What do the Market mood labels mean?",
         "answer": "The score maps to five labels. Above +50 reads Strong bullish, above +18 Bullish, between −18 and +18 "
                   "Neutral / range, below −18 Bearish and below −50 Strong bearish. The labels summarise the four inputs "
                   "at that moment. They describe today's market; they do not forecast the next move or advise a trade.",
         "blocks": [{"type": "table", "head": ["Score", "Label"],
                     "rows": [["Above +50", "Strong bullish"], ["Above +18, up to +50", "Bullish"],
                              ["−18 to +18", "Neutral / range"], ["Below −18, down to −50", "Bearish"],
                              ["Below −50", "Strong bearish"]]}]},
        {"h2": "How does VWAP set the expiry settlement price since 7 Dec 2026?",
         "answer": "Under a SEBI circular of 15 Oct 2026, expiring index derivatives settle on an index value worked out "
                   "from the volume-weighted average prices of its constituent stocks in the last 30 minutes of the cash "
                   "session. Exchanges must publish an indicative index value during that window. The rule took effect on "
                   "7 Dec 2026.",
         "blocks": [{"type": "table", "head": ["Item", "From 7 Dec 2026"],
                     "rows": [["Settlement window", "Last 30 minutes of continuous cash trading, 15:00 to 15:30"],
                              ["Index settlement price", "Index value from constituent VWAPs in that window"],
                              ["Stock derivatives", "VWAP of the stock across all exchanges in that window"],
                              ["Closing auction reference price", "VWAP of the last 15 minutes of continuous trading"]]}]},
        {"h2": "What are the limits of VWAP and breadth?",
         "answer": "VWAP resets every morning, so early in the session it rests on few trades. Breadth treats a small stock "
                   "and a heavyweight the same, so the index can rise while most stocks fall. Sector money uses traded "
                   "value, which large stocks dominate. Read all three as descriptions of the session so far, not forecasts."},
    ],
    "faqs": [
        {"q": "Does the Market mood score use global markets?",
         "a": "No. Global cues such as US, Asian and European indices, crude oil, gold and the rupee can appear next to "
              "Market mood for context, but their moves are not scored. The score uses only breadth, the change in India "
              "VIX, NIFTY PCR (all strikes) and sector money, all from Indian market data."},
        {"q": "Which stocks count in breadth?",
         "a": "Breadth uses the NIFTY 500 plus every stock in the F&O segment. You can also view it by group: Sensex 30, "
              "Nifty 50, Nifty 500, F&O, cash only, and large, mid or small cap. Every page reads the same saved snapshot, so "
              "the up, down, unchanged and not available counts match everywhere."},
        {"q": "Does a Bullish mood label mean the market will rise?",
         "a": "No. The label summarises breadth, India VIX, PCR and sector money at that moment. Markets can turn within "
              "minutes, and a Bullish reading can change to Neutral / range or Bearish later in the day. Samatryx Terminal "
              "describes the market; it gives no buy or sell advice and no forecasts."},
        {"q": "Why are some stocks shown as not available?",
         "a": "A stock is not available when the snapshot has no price for it, for example when it has not traded yet or "
              "its quote did not arrive. Samatryx Terminal counts it separately instead of dropping it, so advancing, "
              "declining, unchanged and not available always add up to the total number of stocks."},
    ],
    "related": [PILLAR, "/tools/dashboard/", "/tools/stock-scanner/"],
    "sources": [SEBI_TIMINGS, NSE_VIX, SEBI_STUDY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


TIMINGS = {
    "path": "/guides/market-timings-expiry-days/",
    "kind": "guide",
    "nav": "Timings and expiry days",
    "title": "Market timings and expiry days 2026–27",
    "description": "NSE and BSE session times, pre-open, the 15:45 F&O close from 7 Dec 2026, and weekly and monthly expiry "
                   "days for NIFTY, BANKNIFTY and SENSEX.",
    "intent": "informational",
    "h1": "NSE and BSE market timings and index expiry days for 2026–27",
    "lead": "Indian equity markets trade from 09:15. Since 7 Dec 2026, equity derivatives trade until 15:45, but contracts "
            "expiring that day stop at 15:30. This guide lists every session, each index's expiry day, and how holidays "
            "move expiries.",
    "proof": ["Times checked against SEBI and NSE pages on 21 Dec 2026",
              "One market calendar for every open or closed check",
              "Closed market shows last values with their time, never 0"],
    "cta": {"label": "See the tools", "href": "/tools/"},
    "summary": "This guide is for traders of NIFTY, BANKNIFTY and SENSEX options who need exact times and dates. It covers "
               "cash and F&O sessions, the pre-open, the closing auction, weekly and monthly expiry days, and holiday shifts "
               "for Dec 2026 to Mar 2027. Times are IST and were checked on 21 Dec 2026.",
    "sections": [
        {"h2": "What are NSE and BSE market timings?",
         "answer": "On a normal day, the cash market's pre-open runs from 09:00 and continuous trading from 09:15 to 15:30. "
                   "A closing auction for F&O stocks runs from 15:30 to 15:40, then a post-close session from 15:50 to "
                   "16:00. Equity derivatives trade from 09:15 to 15:45. All times are IST.",
         "blocks": [{"type": "table", "head": ["Session", "Time (IST)", "Applies to"],
                     "rows": [["Pre-open order entry", "09:00 to 09:08", "Cash market"],
                              ["Pre-open matching and buffer", "09:08 to 09:15", "Cash market"],
                              ["Normal market", "09:15 to 15:30", "Cash market"],
                              ["Closing auction", "15:30 to 15:40", "Cash market, F&O stocks"],
                              ["Post-close session", "15:50 to 16:00", "Cash market, at the closing price"],
                              ["Equity derivatives", "09:15 to 15:45", "Index and stock futures and options"],
                              ["Contracts expiring that day", "Stop at 15:30", "The expiring index contracts"]]}]},
        {"h2": "What changed in F&O timings on 7 Dec 2026?",
         "answer": "From 7 Dec 2026, equity derivatives on NSE and BSE trade from 09:15 to 15:45. On its expiry day, an "
                   "index's expiring contracts stop at 15:30, while its other expiries trade on to 15:45. The cash "
                   "market's closing auction runs from 15:30 to 15:40. This follows a SEBI circular of 15 Oct 2026.",
         "blocks": [{"type": "table", "head": ["Day", "Contracts", "Last trade"],
                     "rows": [["Normal day", "All index futures and options", "15:45"],
                              ["Expiry day of that index", "The expiring contracts", "15:30"],
                              ["Expiry day of that index", "Later expiries", "15:45"]]},
                    {"type": "note", "text": "Example: on Tuesday 29 Dec 2026, NIFTY's 29 Dec contracts stop at 15:30, "
                                             "while its 5 Jan 2027 contracts trade until 15:45. Expiring index contracts "
                                             "now settle on the index value from constituent VWAPs between 15:00 and 15:30."}]},
        {"h2": "When is the pre-open session?",
         "answer": "The cash market's pre-open session runs from 09:00 to 09:15. Orders are collected from 09:00 to about "
                   "09:08, the opening price is found by matching, and normal trading starts at 09:15. Index options do not "
                   "trade in this cash pre-open. Samatryx Terminal records option data from 09:15."},
        {"h2": "Which day do NIFTY, BANKNIFTY and SENSEX options expire?",
         "answer": "NSE index contracts expire on Tuesdays and BSE index contracts on Thursdays. NIFTY has weekly options "
                   "every Tuesday and monthly options on the last Tuesday. BANKNIFTY, FINNIFTY and MIDCPNIFTY have monthly "
                   "options only, on the last Tuesday. SENSEX has weekly options every Thursday and monthly options on the "
                   "last Thursday.",
         "blocks": [EXPIRY_TABLE,
                    {"type": "note", "text": "SEBI's circular of 26 May 2025 limits each exchange to one expiry weekday, "
                                             "Tuesday or Thursday, and one weekly benchmark index option. NSE moved to "
                                             "Tuesday from 1 Sep 2025; BSE moved SENSEX to Thursday for contracts expiring "
                                             "after 1 Sep 2025."}]},
        {"h2": "What happens when an expiry day is a holiday?",
         "answer": "The contract expires on the previous trading day. If a Tuesday is an NSE trading holiday, that week's "
                   "NIFTY options expire on the Monday, and BSE applies the same rule to SENSEX Thursdays. The next case is "
                   "Republic Day: 26 Jan 2027 is a Tuesday, so NSE's January 2027 monthly contracts expire on Monday 25 Jan "
                   "2027.",
         "blocks": [{"type": "table", "head": ["Holiday", "Weekday", "NIFTY expiry moved to"],
                     "rows": [["Holi, 3 Mar 2026", "Tuesday", "Monday 2 Mar 2026"],
                              ["Shri Mahavir Jayanti, 31 Mar 2026", "Tuesday", "Monday 30 Mar 2026, monthly"],
                              ["Dr. Baba Saheb Ambedkar Jayanti, 14 Apr 2026", "Tuesday", "Monday 13 Apr 2026"],
                              ["Dussehra, 20 Oct 2026", "Tuesday", "Monday 19 Oct 2026"],
                              ["Diwali Balipratipada, 10 Nov 2026", "Tuesday", "Monday 9 Nov 2026"],
                              ["Guru Nanak Jayanti, 24 Nov 2026", "Tuesday", "Monday 23 Nov 2026, monthly"],
                              ["Republic Day, 26 Jan 2027", "Tuesday", "Monday 25 Jan 2027, monthly"]]},
                    {"type": "note", "text": "The 2026 rows apply NSE's previous-trading-day rule to NSE's 2026 holiday "
                                             "list. The 25 Jan 2027 date is the expiry the exchange has listed."}]},
        {"h2": "What are the next expiry dates up to March 2027?",
         "answer": "By the exchanges' rules and the contracts listed so far, December ends with NIFTY's monthly expiry on "
                   "Tuesday 29 Dec 2026 and SENSEX's on Thursday 31 Dec 2026. January 2027 has NIFTY weekly expiries on 5, "
                   "12 and 19 Jan, a Monday monthly on 25 Jan, and SENSEX monthly on 28 Jan. The table lists more.",
         "blocks": [{"type": "table", "head": ["Contract", "Dec 2026", "Jan 2027", "Feb 2027", "Mar 2027"],
                     "rows": [["NIFTY weekly", "22 Dec", "5, 12, 19 Jan", "Tuesdays", "Tuesdays"],
                              ["NIFTY monthly", "29 Dec", "25 Jan, Monday", "23 Feb", "30 Mar"],
                              ["BANKNIFTY, FINNIFTY, MIDCPNIFTY monthly", "29 Dec", "25 Jan, Monday", "23 Feb", "30 Mar"],
                              ["SENSEX weekly", "24 Dec", "7, 14, 21 Jan", "Thursdays", "Thursdays"],
                              ["SENSEX monthly", "31 Dec", "28 Jan", "25 Feb", "25 Mar"]]},
                    {"type": "note", "text": "Dates after 31 Dec 2026 can move once NSE and BSE publish their 2027 holiday "
                                             "lists."}]},
        {"h2": "Which holidays are left in 2026, and is the 2027 list out?",
         "answer": "The only trading holiday left in 2026 is Christmas, Friday 25 Dec 2026, when NSE and BSE are shut. MCX "
                   "is also closed that day. When we checked on 21 Dec 2026, we did not find the exchanges' 2027 trading "
                   "holiday lists. Until they are published, treat expiry dates in 2027 as subject to change.",
         "blocks": [{"type": "p", "text": "NSE's 2026 list, circular NSE/FAOP/71777 of 12 Dec 2025, had 15 weekday "
                                          "holidays; NSE later added 15 Jan 2026 for municipal elections. The Market "
                                          "Holidays page under Tools in Samatryx Terminal carries the same list as its own "
                                          "market calendar."}]},
        {"h2": "How does Samatryx Terminal show the session and a closed market?",
         "answer": "The Levels and session phases page shows the day as five phases, from Opening range forms to Last 45 "
                   "minutes, with a marker for now. Every card carries a data badge. When the market is closed, cards show "
                   "the last values from the close with their time, never zeros or an empty screen.",
         "blocks": [{"type": "table", "head": ["Phase", "Time (IST)"],
                     "rows": [["Opening range forms", "09:15 to 09:30"], ["Trend window", "09:30 to 11:30"],
                              ["Lunch chop", "11:30 to 13:30"], ["Europe opens · second move", "13:30 to 14:45"],
                              ["Last 45 minutes: fast price moves are common", "14:45 to 15:30"]]},
                    {"type": "note", "text": "The phases are labels for the cash session's usual rhythm. They do not say "
                                             "what any one session will do."}]},
    ],
    "faqs": [
        {"q": "Do index options trade until 15:45 on their expiry day?",
         "a": "No. Since 7 Dec 2026, an index's contracts that expire that day stop trading at 15:30. Its other expiries, "
              "and other indices' contracts, trade until 15:45. On Tuesday 29 Dec 2026, for example, NIFTY's 29 Dec "
              "contracts stop at 15:30 and its 5 Jan 2027 contracts trade on."},
        {"q": "Is the market open on 25 Dec 2026?",
         "a": "No. Friday 25 Dec 2026 is Christmas, a trading holiday on NSE and BSE, and MCX is closed too. The last "
              "session before it is Thursday 24 Dec 2026, which is also a SENSEX weekly expiry. Trading resumes on Monday 28 "
              "Dec 2026, and pivot levels that day come from 24 Dec."},
        {"q": "Why does the January 2027 monthly expiry fall on a Monday?",
         "a": "NSE's monthly contracts expire on the last Tuesday of the month. In January 2027 that is 26 Jan, Republic "
              "Day, a trading holiday. The rule moves expiry to the previous trading day, so NIFTY, BANKNIFTY, FINNIFTY and "
              "MIDCPNIFTY January contracts expire on Monday 25 Jan 2027. SENSEX's January monthly stays on Thursday 28 Jan."},
        {"q": "Does BANKNIFTY still have weekly options?",
         "a": "No. SEBI allows each exchange one weekly benchmark index option. On NSE that is NIFTY, so BANKNIFTY, "
              "FINNIFTY and MIDCPNIFTY have monthly options only, expiring on the last Tuesday. On BSE the weekly option is "
              "SENSEX, on Thursdays. Samatryx Terminal's straddle chart follows the three nearest expiries of each index."},
        {"q": "What does Samatryx Terminal show on weekends and holidays?",
         "a": "It shows the last completed session's values, never zeros or a blank screen. Index cards, the option chain "
              "and straddles keep their last prices and open interest with the time they were recorded, and the data badge "
              "reads Closed. Pivot levels come from the last completed session, and live updates resume at 09:15."},
    ],
    "related": [PILLAR, "/tools/dashboard/", "/tools/straddle-chart/"],
    "sources": [SEBI_TIMINGS, NSE_TIMINGS, NSE_NIFTY_FO, BSE_EXPIRY],
    "updated": UPDATED,
    "author": AUTHOR,
    "noindex": False,
}


PAGES = [OPEN_INTEREST, PUT_CALL_RATIO, STRADDLE, PIVOTS, VWAP_BREADTH, TIMINGS]
