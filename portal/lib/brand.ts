// Single source of truth for the product's user-facing name AND brand assets. Change PRODUCT_NAME
// here to rename every visible label in the portal (header, login, document title); change a path
// here to swap an asset everywhere. Internal module names stay. The files live in portal/public
// (favicon set at the web root so browsers/manifest find them; marks + lockups under /brand).
// Each asset carries its intrinsic aspect ratio so consumers can set width+height (no layout
// shift, no stretching) while staying crisp at any size (SVG).

export const PRODUCT_NAME = "OwlSOC";
export const PORTAL_TITLE = `${PRODUCT_NAME} — Portal`;

// Night Watch deep-ink — the brand ground colour (favicon tile / PWA theme).
export const BRAND_THEME_COLOR = "#0B1220";

export interface BrandAsset {
  src: string;
  /** intrinsic width / height — multiply a chosen height by this to get the width */
  aspect: number;
}

export const BRAND_ASSETS = {
  /** square owl mark, transparent — anywhere a tight square mark fits (collapsed nav, avatars) */
  mark: { src: "/brand/owlsoc-mark.svg", aspect: 1 } satisfies BrandAsset,
  /** square owl mark on the deep-ink tile */
  markDark: { src: "/brand/owlsoc-mark-darkbg.svg", aspect: 1 } satisfies BrandAsset,
  /** horizontal lockup, light text — the app headers (dark UI). viewBox 6767.4×2429.9 */
  horizontal: { src: "/brand/owlsoc-horizontal.svg", aspect: 6767.4 / 2429.9 } satisfies BrandAsset,
  /** horizontal lockup, dark text — light surfaces */
  horizontalOnLight: {
    src: "/brand/owlsoc-horizontal-on-light.svg",
    aspect: 6767.4 / 2429.9,
  } satisfies BrandAsset,
  /** stacked lockup, light text — login / splash hero. viewBox 5112.7×4289.2 */
  stacked: { src: "/brand/owlsoc-stacked.svg", aspect: 5112.7 / 4289.2 } satisfies BrandAsset,
  /** 1200×630 Open Graph / share card */
  ogCard: { src: "/brand/owlsoc-og-card.png", aspect: 1200 / 630 } satisfies BrandAsset,
} as const;

/** The favicon / app-icon set (web root). Referenced from the Next metadata + site.webmanifest. */
export const FAVICONS = {
  ico: "/favicon.ico",
  png16: "/icon-16.png",
  png32: "/icon-32.png",
  png48: "/icon-48.png",
  appleTouch: "/apple-touch-icon.png",
  png192: "/icon-192.png",
  png512: "/icon-512.png",
  manifest: "/site.webmanifest",
} as const;
