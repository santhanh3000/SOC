import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, Hanken_Grotesk, JetBrains_Mono } from "next/font/google";

import { BRAND_ASSETS, BRAND_THEME_COLOR, FAVICONS, PORTAL_TITLE, PRODUCT_NAME } from "@/lib/brand";

import "./globals.css";

// Distinctive type, self-hosted at build time (no runtime flash). Display = characterful grotesque;
// body = warm, legible grotesque; mono = the analyst's font for IOCs / IDs / evidence refs.
const display = Bricolage_Grotesque({
  subsets: ["latin"],
  variable: "--font-display",
  display: "swap",
});
const body = Hanken_Grotesk({ subsets: ["latin"], variable: "--font-body", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono", display: "swap" });

const description = `The AI security operations console for ${PRODUCT_NAME}.`;

export const metadata: Metadata = {
  title: PORTAL_TITLE,
  description,
  // Favicon / app-icon set + manifest, all from the brand single source (lib/brand.ts). The files
  // live at the web root of portal/public so browsers and the manifest resolve them directly.
  manifest: FAVICONS.manifest,
  icons: {
    icon: [
      { url: FAVICONS.ico, sizes: "any" },
      { url: FAVICONS.png16, sizes: "16x16", type: "image/png" },
      { url: FAVICONS.png32, sizes: "32x32", type: "image/png" },
      { url: FAVICONS.png48, sizes: "48x48", type: "image/png" },
    ],
    apple: [{ url: FAVICONS.appleTouch, sizes: "180x180" }],
  },
  openGraph: {
    title: PORTAL_TITLE,
    description,
    siteName: PRODUCT_NAME,
    images: [{ url: BRAND_ASSETS.ogCard.src, width: 1200, height: 630, alt: PRODUCT_NAME }],
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: PORTAL_TITLE,
    description,
    images: [BRAND_ASSETS.ogCard.src],
  },
};

// Night Watch deep-ink as the browser/PWA theme colour (single source of truth).
export const viewport: Viewport = {
  themeColor: BRAND_THEME_COLOR,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable} ${mono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
