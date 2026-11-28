import { describe, expect, it } from "vitest";

import { addDays, formatHours, isoDate, mondayOf, personName } from "./people";

describe("people helpers", () => {
  it("names people by display name, falling back to the email's local part", () => {
    expect(personName({ display_name: "Sara Q.", email: "s@x.test" })).toBe("Sara Q.");
    expect(personName({ display_name: "  ", email: "omar.k@x.test" })).toBe("omar.k");
  });

  it("finds the Monday of a week without timezone drift", () => {
    expect(isoDate(mondayOf(new Date(2026, 11, 6)))).toBe("2026-11-30"); // Sunday
    expect(isoDate(mondayOf(new Date(2026, 10, 30)))).toBe("2026-11-30"); // Monday
    expect(isoDate(addDays(new Date(2026, 10, 30), 7))).toBe("2026-12-07");
  });

  it("formats hours compactly", () => {
    expect(formatHours(7)).toBe("7h");
    expect(formatHours(3.5)).toBe("3.5h");
    expect(formatHours(1.25)).toBe("1.25h");
  });
});
