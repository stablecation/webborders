import en from "../locales/en.json";
import { LOCALES, translate } from "../index";

const flatten = (obj, prefix = "") =>
  Object.entries(obj).flatMap(([k, v]) => (typeof v === "object" ? flatten(v, `${prefix}${k}.`) : [`${prefix}${k}`]));

describe("i18n", () => {
  it("interpolates variables", () => {
    expect(translate(en, "common.insufficient_hint", { min: 3, hours: 6 })).toContain("at least 3 measurements");
  });

  it("returns the key for missing messages", () => {
    expect(translate(en, "does.not.exist")).toBe("does.not.exist");
  });

  it("every registered locale defines all English keys", () => {
    const keys = flatten(en);
    Object.values(LOCALES).forEach(({ messages }) => {
      expect(flatten(messages)).toEqual(expect.arrayContaining(keys));
    });
  });
});
