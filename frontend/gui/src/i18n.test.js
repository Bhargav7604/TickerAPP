import { ENGLISH_ONLY, GLOSSARY, glossaryText, marketSummary, readLanguage, speechLang, t, translate } from "./i18n";
import { ADVICE_REPLY, answerQuestion } from "./components/home";

const card = { key: "nifty", label: "NIFTY", price: 22540.5, direction: { label: "Going up" }, bigPlayers: { label: "Futures positions rising as price falls" },
  trap: { message: "Careful. This rise may not last. Don't chase it." }, light: { label: "High-risk conditions" },
  range: { text: "NIFTY will most likely stay between 22,150 and 23,100 until expiry on 3 Nov 2026 (about a 2 in 3 chance)." } };

test("A5: English only until translations of the new wording are approved", () => {
  expect(ENGLISH_ONLY).toBe(true);
  localStorage.setItem("utraders-language", "hi");
  expect(readLanguage()).toBe("en");
  expect(translate("Going up", "hi")).toBe("Going up");
  expect(translate("SENSEX options expire tomorrow.", "kn")).toBe("SENSEX options expire tomorrow.");
  expect(t("Must know today", "te")).toBe("Must know today");
  expect(glossaryText(GLOSSARY.find(([term]) => term === "PCR"), "te").meaning).toMatch(/^Put open interest/);
  expect(speechLang("te")).toBe("en-IN");
  expect(GLOSSARY.every(entry => entry.length === 6)).toBe(true);
});

test("summary for voice and WhatsApp uses the exact A5 words", () => {
  expect(marketSummary([card], "hi")).toBe("NIFTY 22,541. Going up. Futures positions rising as price falls. Careful. This rise may not last. Don't chase it. High-risk conditions.");
});

test("Voice Ask describes the market and refuses buy, sell or do questions", () => {
  const other = { ...card, key: "sensex", label: "SENSEX" };
  expect(answerQuestion("what is nifty doing", [card, other], "en")).toMatch(/^NIFTY 22,541/);
  expect(answerQuestion("nifty range", [card, other], "en")).toContain("22,150");
  expect(answerQuestion("hello", [card, other], "en").split("NIFTY").length).toBe(2);
  for (const question of ["should I buy nifty", "what to sell today", "what do I do now", "Bank Nifty buy or sell?", "when to exit"]) {
    expect(answerQuestion(question, [card, other], "en")).toBe("Samatryx describes the market. It does not give buy or sell advice.");
  }
  expect(ADVICE_REPLY).toBe("Samatryx describes the market. It does not give buy or sell advice.");
});
