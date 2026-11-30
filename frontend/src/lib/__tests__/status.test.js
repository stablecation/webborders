import { formatMs, formatRatio, statusKey, timeAgo } from "../status";

describe("statusKey", () => {
  it("only calls availability confirmed when corroborated", () => {
    expect(statusKey("available", "corroborated", "community")).toBe("status.available_confirmed");
    expect(statusKey("available", "single_vantage", "community")).toBe("status.available_single");
  });

  it("never presents datacenter results as countrywide availability", () => {
    expect(statusKey("available", "corroborated", "datacenter")).toBe("status.available_datacenter");
  });

  it("falls back to insufficient data for unknown values", () => {
    expect(statusKey(undefined)).toBe("status.insufficient_data");
    expect(statusKey("blocked")).toBe("status.insufficient_data");
    expect(statusKey("unreachable")).toBe("status.unreachable");
  });
});

describe("formatters", () => {
  it("formats missing values as a dash instead of zero", () => {
    expect(formatMs(null)).toBe("—");
    expect(formatRatio(undefined)).toBe("—");
  });

  it("formats durations and ratios", () => {
    expect(formatMs(4.25)).toBe("4.3 ms");
    expect(formatMs(250)).toBe("250 ms");
    expect(formatMs(12500)).toBe("12.5 s");
    expect(formatRatio(1)).toBe("100%");
    expect(formatRatio(0.9123)).toBe("91.2%");
  });

  it("describes relative time", () => {
    const now = Date.parse("2026-01-01T12:00:00Z");
    expect(timeAgo("2026-01-01T11:59:30Z", now)).toBe("30s ago");
    expect(timeAgo("2026-01-01T09:00:00Z", now)).toBe("3h ago");
    expect(timeAgo(null, now)).toBe("never");
  });
});
