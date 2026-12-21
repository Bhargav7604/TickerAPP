// General terms for the six legal pages (21 Dec 2026). They stand until the lawyer-reviewed text replaces them.
// Each page: an introduction, then sections of paragraphs and/or bullet points.

export const LEGAL_UPDATED = "21 Dec 2026";
export const CONTACT_PHONE = "+91 96065 68676";
export const WEBSITE = "samatryx.trade";

export const LEGAL_TEXT = {
  terms: {
    intro: "These terms apply when you use Samatryx Terminal (“Samatryx”, “we”, “us”), on the website or on a phone. By creating an account or using the service you agree to them. If you do not agree, please do not use Samatryx.",
    sections: [
      { heading: "1. What Samatryx is", paragraphs: [
        "Samatryx Terminal is a market-data and analytics tool for Indian markets. It shows prices, open interest, levels, money flow and similar information, worked out from market data, and describes what the market is doing in plain words.",
        "Samatryx is not a stockbroker, investment adviser or research analyst registered with SEBI. It does not give investment advice, tips or buy or sell recommendations, and it does not place orders for you. Every trading decision you make is your own.",
      ] },
      { heading: "2. Your account", bullets: [
        "You must be at least 18 years old and able to enter into a contract under Indian law.",
        "Give correct details when you sign up (name, email, mobile) and keep them up to date.",
        "Keep your password secret. One account is for one person; do not share it or sell access to it. An account signs in on one device at a time.",
        "You are responsible for what happens under your account. Tell us at once if you think someone else has used it.",
      ] },
      { heading: "3. Plans, coupons and payment", bullets: [
        "Plans, prices and what each plan includes are shown on the pricing page. Prices are shown per month and exclude GST unless stated; GST is added when you pay.",
        "A plan gives access for the period shown. Unless you cancel, a plan renews at the end of each period at the price then in force. You can cancel any time before the renewal date; access continues until the end of the period already paid for.",
        "A coupon gives the free access stated with it, once per account. Coupons have no cash value, cannot be exchanged and may be withdrawn or changed by us. When a free period ends, a paid plan is needed to continue.",
        "Some coupons ask you to join our WhatsApp community. Your use of WhatsApp is governed by WhatsApp's own terms.",
        "Refunds are covered by our Refund policy.",
      ] },
      { heading: "4. Market data", paragraphs: [
        "Market data comes from exchanges and data suppliers through third parties. It can be delayed, incomplete or wrong, and a feed can stop without notice (for example when a broker login expires or an exchange is closed). Calculations depend on that data. Always check prices with your broker before you trade.",
      ] },
      { heading: "5. Fair use", bullets: [
        "Use Samatryx for your own trading and learning only.",
        "Do not copy, resell, republish or redistribute the data, screens or reports, in whole or in part, without our written permission.",
        "Do not scrape the service, use bots, overload it, test its security or try to get around sign-in, plan or device limits.",
        "Do not use Samatryx for anything unlawful, including market manipulation.",
      ] },
      { heading: "6. Intellectual property", paragraphs: [
        "The Samatryx name, logo, software, designs and text belong to us or our licensors. Charts use TradingView's lightweight-charts library and TradingView widgets under their licences. Using the service does not give you any ownership of it.",
      ] },
      { heading: "7. No guarantee", paragraphs: [
        "The service is provided “as is” and “as available”. We work to keep it accurate and running, but we do not promise that it will be error-free, uninterrupted or fit for any particular purpose, or that any result will follow from using it.",
      ] },
      { heading: "8. Limit of liability", paragraphs: [
        "Trading in shares, futures, options and commodities can lose money. To the extent the law allows, we are not responsible for any trading loss, lost profit or indirect loss arising from your use of Samatryx or from data that was late, missing or wrong. If we are found responsible for anything, our total liability is limited to the fees you paid us in the three months before the claim.",
      ] },
      { heading: "9. Suspension and closing an account", paragraphs: [
        "We may suspend or close an account that breaks these terms, shares access or puts the service at risk. You can delete your account at any time from Settings; see the Privacy policy for what happens to your data.",
      ] },
      { heading: "10. Changes", paragraphs: [
        "We may change the service, the plans or these terms. When we change the terms we will update the date on this page, and for important changes we will tell you in the app or by email. Using Samatryx after a change means you accept the new terms.",
      ] },
      { heading: "11. Law and disputes", paragraphs: [
        "These terms are governed by the laws of India. Please contact us first (see Complaint Contact) so we can try to resolve any problem. Any dispute that cannot be resolved this way is subject to the jurisdiction of the competent courts in India.",
      ] },
    ],
  },

  privacy: {
    intro: "This policy explains what personal data Samatryx Terminal collects, why, and the choices you have. We follow India's Digital Personal Data Protection Act, 2023.",
    sections: [
      { heading: "What we collect", bullets: [
        "Account details: your name, email address, mobile number, what you trade, and your password (stored only as a one-way hash, never in plain text).",
        "Plan details: your plan, coupon use, payment status and invoices. Card, UPI and bank details are handled by the payment company and are not stored by us.",
        "What you save in the app: watchlists, settings, price alerts and similar preferences.",
        "Technical data: sign-in times, device and browser type, IP address and error logs, used to keep the service secure and working.",
        "Website forms: when you ask for a call back, a walkthrough or the newsletter, your name, mobile number, email, what you trade, the page you used, the advert or link that brought you (if any) and the time you agreed to be contacted.",
      ] },
      { heading: "Why we use it", bullets: [
        "To create and secure your account, including the six-digit codes we send to verify your email or reset your password.",
        "To give you the service you signed up for, keep your settings and send the alerts you switch on.",
        "To manage plans, coupons, payments and invoices, and to meet tax and legal duties.",
        "To answer your questions and complaints, and to tell you about important changes to the service.",
        "To reply to a call-back or walkthrough request, and to send the newsletter and welcome emails you asked for. Every email has an unsubscribe link.",
        "If you accept analytics cookies: to count visits, sign-ups and enquiries, and to measure our adverts.",
      ] },
      { heading: "What we do not do", paragraphs: [
        "We do not sell your personal data. Analytics and advertising cookies are used only if you accept them (see Cookies below). We do not read your broker account; Samatryx cannot place orders for you.",
      ] },
      { heading: "Who we share it with", paragraphs: [
        "Only with service providers who help us run Samatryx (cloud hosting, email delivery and, when payments are on, the payment company), under confidentiality, and when the law requires it.",
        "Only if you accept analytics cookies: Google (Analytics and Tag Manager) and Meta (Pixel) receive the pages you visit and events such as a form sent or an account created, to measure visits and adverts. If you message us on WhatsApp, WhatsApp (Meta) handles that chat under its own policy.",
      ] },
      { heading: "Where it is kept and for how long", paragraphs: [
        "Your data is stored on secure servers in India (Mumbai). We keep it while your account is open. When you delete your account we delete your personal data, except invoices and records we must keep by law, which are kept for the period the law requires.",
      ] },
      { heading: "Your choices and rights", bullets: [
        "See and download your data: Settings, Download my data.",
        "Correct your details by contacting us.",
        "Delete your account and data: Settings, Delete my account.",
        "Withdraw consent to optional emails at any time with the unsubscribe link in each email, and change your cookie choice with Cookie settings at the bottom of the website.",
        "Raise a concern with us (see Complaint Contact) and, if needed, with the Data Protection Board of India.",
      ] },
      { heading: "Cookies and storage on your device", paragraphs: [
        "Necessary storage: Samatryx keeps your sign-in, preferences (such as theme, chart settings and page order) and your cookie choice in your browser's storage so the app works. This is always on.",
        "Analytics and advertising cookies: only if you choose Accept analytics in the cookie bar do we load Google Analytics, Google Tag Manager and the Meta Pixel. If you choose Only necessary, none of them load. You can change your choice at any time with Cookie settings at the bottom of the website.",
        "The TradingView charts we embed are loaded from TradingView and follow their policy.",
      ] },
      { heading: "Security", paragraphs: [
        "Connections are encrypted, passwords are hashed, sign-in attempts are limited and an account signs in on one device at a time. No system is perfectly secure; please use a strong password that you do not use elsewhere.",
      ] },
      { heading: "Children", paragraphs: ["Samatryx is for adults. We do not knowingly collect data from anyone under 18."] },
      { heading: "Changes", paragraphs: ["We will update the date on this page when this policy changes, and tell you about important changes."] },
    ],
  },

  refund: {
    intro: "This policy explains when fees paid for Samatryx Terminal are refunded.",
    sections: [
      { heading: "Plans", paragraphs: [
        "Plans are paid in advance and access starts as soon as payment succeeds, so fees are generally not refundable, including for a part of a period that was not used.",
      ] },
      { heading: "Cancelling", paragraphs: [
        "You can cancel at any time from Settings, Plans. Cancelling stops the next renewal; your access continues until the end of the period already paid for. No further amount is charged.",
      ] },
      { heading: "When we do refund", bullets: [
        "You were charged twice for the same period.",
        "You were charged but your plan was not activated, and we could not fix it within 3 working days.",
        "The service was unavailable for a long period because of a fault on our side.",
      ] },
      { heading: "How to ask", paragraphs: [
        "Contact us within 7 days of the payment (see Complaint Contact) with your registered email and the invoice number. Approved refunds are paid to the original payment method, usually within 7 to 10 working days; the bank or payment company may take longer to show it.",
      ] },
      { heading: "Coupons and free periods", paragraphs: [
        "Free access from a coupon involves no payment, so there is nothing to refund. A coupon cannot be exchanged for cash.",
      ] },
      { heading: "Taxes", paragraphs: ["GST that has been paid to the government is refunded only as the GST rules allow."] },
    ],
  },

  "risk-notice": {
    intro: "Please read this before you use Samatryx Terminal to look at the markets.",
    sections: [
      { heading: "Information, not advice", paragraphs: [
        "Samatryx Terminal is a market-data and analytics tool. It describes the market; it does not tell you what to buy or sell. Samatryx is not registered with SEBI as an investment adviser or research analyst, and nothing in the app is a recommendation or an offer to buy or sell any security or contract.",
      ] },
      { heading: "Trading is risky", bullets: [
        "Futures and options (F&O) are high risk. Losses can be quick and can be larger than the amount you put in.",
        "SEBI's studies of individual traders in equity futures and options have found that about nine in ten of them lost money.",
        "Patterns, levels and signals describe the past and the present. They do not predict the future and can be wrong.",
        "Only trade with money you can afford to lose, and keep to your own limits.",
      ] },
      { heading: "Data can be wrong or late", paragraphs: [
        "Prices, open interest and other data come from exchanges and data suppliers through third parties. They can be delayed, missing or incorrect, and a feed can stop without notice. Check prices with your broker before you place an order.",
      ] },
      { heading: "Your decisions", paragraphs: [
        "Every trade you place is your own decision and responsibility. If you need advice suited to you, speak to a SEBI-registered investment adviser.",
      ] },
    ],
  },

  methodology: {
    intro: "How Samatryx Terminal gets its data and works out what it shows. All times are in Indian Standard Time (IST).",
    sections: [
      { heading: "Where the data comes from", bullets: [
        "Indian prices, open interest and candles: exchange data received through our market-data provider, streamed live while the market is open.",
        "Global prices and the Dow futures chart: TradingView widgets loaded in your browser.",
        "Index member lists, the F&O ban list and filings: NSE's published files.",
        "News: headlines and links from the publishers' public feeds.",
      ] },
      { heading: "How often it updates", paragraphs: [
        "Live prices update as trades happen. Option open interest is recorded every 3 minutes while the market is open. Every screen shows the time of its data. Outside market hours, or when the data feed's daily login has expired, screens show the last data received.",
      ] },
      { heading: "How things are worked out", bullets: [
        "Daily levels (pivot, support and resistance) use standard published formulas on the previous completed trading day's high, low and close. They are shown only when that data passes basic checks (the close lies between the low and the high).",
        "Put–call ratio (PCR) is total put open interest divided by total call open interest for one expiry: across all strikes, near the at-the-money strike, and for the change in open interest. It always shows its expiry and time.",
        "VWAP is the volume-weighted average price from the start of the trading day.",
        "Chart indicators use their standard definitions: simple and exponential moving averages, Bollinger Bands (20 periods, 2 standard deviations) and RSI (14 periods, Wilder's smoothing).",
        "Market summaries (for example “Signals mostly agree”, “Mixed signals” or “High-risk conditions”) combine several of these checks into a description of current conditions. They are not instructions to trade.",
      ] },
      { heading: "Limits", paragraphs: [
        "Calculations are only as good as the data behind them. Unusual events (such as contract rollovers, corporate actions or exchange outages) can make a figure misleading for a time; where we can detect this, the figure is marked as being checked or not available.",
      ] },
    ],
  },

  complaints: {
    intro: "If something is not right, tell us. We aim to put it right quickly.",
    sections: [
      { heading: "How to reach us", bullets: [
        `Phone and WhatsApp: ${CONTACT_PHONE}`,
        `Website: ${WEBSITE}`,
        "Please include your registered email or mobile number, and for a payment the invoice number.",
      ] },
      { heading: "What happens next", bullets: [
        "We acknowledge your complaint within 2 working days.",
        "We aim to resolve it within 15 working days and will tell you if we need longer and why.",
        "If you are not satisfied with the answer, ask for the complaint to be reviewed by the founder; we reply within a further 15 working days.",
      ] },
      { heading: "Personal data concerns", paragraphs: [
        "Questions or complaints about your personal data can be sent the same way. If you are not satisfied with our answer, you can approach the Data Protection Board of India.",
      ] },
    ],
  },
};
