// Inline SVG nav icons for the operator rail. Monochrome, currentColor, 16px.
// Replaces the Unicode glyphs that render inconsistently across platforms.

const S = { width: 16, height: 16, viewBox: "0 0 16 16", fill: "none", stroke: "currentColor", strokeWidth: 1.5, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

export const IconGrid = () => (
  <svg {...S}><rect x="2" y="2" width="5" height="5" rx="1" /><rect x="9" y="2" width="5" height="5" rx="1" /><rect x="2" y="9" width="5" height="5" rx="1" /><rect x="9" y="9" width="5" height="5" rx="1" /></svg>
);
export const IconTarget = () => (
  <svg {...S}><circle cx="8" cy="8" r="6" /><circle cx="8" cy="8" r="3" /><circle cx="8" cy="8" r="0.5" fill="currentColor" stroke="none" /></svg>
);
export const IconTriangle = () => (
  <svg {...S}><path d="M8 2.5L14 13.5H2Z" /></svg>
);
export const IconExchange = () => (
  <svg {...S}><path d="M3 6h8M11 6l-2.5-2.5" /><path d="M13 10H5M5 10l2.5 2.5" /></svg>
);
export const IconHalf = () => (
  <svg {...S}><circle cx="8" cy="8" r="6" /><path d="M8 2a6 6 0 010 12" fill="currentColor" stroke="none" /></svg>
);
export const IconHexagon = () => (
  <svg {...S}><path d="M8 1.5L13.5 4.75V11.25L8 14.5L2.5 11.25V4.75Z" /></svg>
);
export const IconSquareStack = () => (
  <svg {...S}><rect x="3" y="5" width="10" height="8" rx="1.5" /><path d="M5 5V4a1.5 1.5 0 011.5-1.5h3A1.5 1.5 0 0111 4v1" /></svg>
);
export const IconCases = () => (
  <svg {...S}><rect x="2" y="3" width="12" height="10" rx="1.5" /><path d="M2 7h12" /></svg>
);
