import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { setErrorLocale } from "@zorvak/api-client";
import { afterEach } from "vitest";

// Error language is module state set by PreferencesProvider; reset between tests.
afterEach(() => {
  cleanup();
  setErrorLocale("en");
});
