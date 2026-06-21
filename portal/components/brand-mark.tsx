// The product mark + lockup, consuming the real brand assets via the single source of truth
// (lib/brand.ts). Plain <img> with explicit width/height computed from each asset's intrinsic
// aspect ratio — crisp at any size (SVG), correct proportions, no layout shift. All name text
// comes from PRODUCT_NAME; the wordmark inside the lockup artwork is the brand's own.

import { BRAND_ASSETS, PRODUCT_NAME } from "@/lib/brand";

export function BrandMark({ size = 26 }: { size?: number }) {
  return (
    <img
      src={BRAND_ASSETS.mark.src}
      alt={PRODUCT_NAME}
      width={size}
      height={size}
      className="shrink-0"
    />
  );
}

export function BrandLockup({ subtitle, height = 30 }: { subtitle?: string; height?: number }) {
  const width = Math.round(height * BRAND_ASSETS.horizontal.aspect);
  return (
    <span className="flex items-center gap-2.5">
      <span className="flex flex-col leading-none">
        <img
          src={BRAND_ASSETS.horizontal.src}
          alt={PRODUCT_NAME}
          width={width}
          height={height}
          className="shrink-0"
        />
        {subtitle ? (
          <span className="mt-1 text-[0.62rem] font-medium uppercase tracking-[0.16em] text-ink-faint">
            {subtitle}
          </span>
        ) : null}
      </span>
    </span>
  );
}

/** Stacked lockup (mark above wordmark) — the login / splash hero on the Night Watch dark. */
export function BrandStacked({ height = 128 }: { height?: number }) {
  const width = Math.round(height * BRAND_ASSETS.stacked.aspect);
  return (
    <img
      src={BRAND_ASSETS.stacked.src}
      alt={PRODUCT_NAME}
      width={width}
      height={height}
      className="shrink-0"
    />
  );
}
