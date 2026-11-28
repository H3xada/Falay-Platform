import "@zorvak/design-tokens/tokens.css";
import "./globals.css";

import type { Metadata, Viewport } from "next";
import { IBM_Plex_Sans_Arabic, Inter } from "next/font/google";
import type { ReactNode } from "react";

import { AppShell } from "@/components/AppShell";
import { SessionProvider } from "@/lib/session";
import { PreferencesProvider } from "@/lib/preferences";

// Brand typography: Inter (UI, English) and IBM Plex Sans Arabic (Arabic UI). Both are
// SIL Open Font License fonts, self-hosted by next/font at build time.
const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-inter",
  display: "swap",
});
const plexArabic = IBM_Plex_Sans_Arabic({
  subsets: ["arabic"],
  weight: ["400", "500", "600"],
  variable: "--font-plex-arabic",
  display: "swap",
});

export const metadata: Metadata = {
  title: { default: "Falay — Workload Intelligence", template: "%s · Falay" },
  description: "Work. Beautifully balanced. Transparent team capacity and explainable, manager-approved assignments by Zorvak Labs.",
  applicationName: "Falay",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#F5F5F7" },
    { media: "(prefers-color-scheme: dark)", color: "#000000" },
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" dir="ltr" className={`${inter.variable} ${plexArabic.variable}`}>
      <body>
        <PreferencesProvider><SessionProvider>
          <AppShell>{children}</AppShell>
        </SessionProvider></PreferencesProvider>
      </body>
    </html>
  );
}
