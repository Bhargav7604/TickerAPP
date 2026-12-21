import { formatDate, formatDateIst } from "./dates";

test("B12: one date format, 28 Sep 2027", () => {
  expect(formatDate("2027-09-28")).toBe("28 Sep 2027");
  expect(formatDate("2026-12-08")).toBe("8 Dec 2026");
  expect(formatDate("2026-12-29", false)).toBe("29 Dec");
  expect(formatDate(new Date(2027, 8, 28))).toBe("28 Sep 2027");
  expect(formatDate("not a date")).toBe("");
  expect(formatDateIst(Date.parse("2027-09-27T20:00:00Z") / 1000)).toBe("28 Sep 2027");   // 01:30 IST next day
});
