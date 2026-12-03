// The real app's type system: Bricolage Grotesque (display/headings), Hanken Grotesk (body),
// JetBrains Mono (IOCs / IDs / evidence refs). Loaded via @remotion/google-fonts so the renderer
// blocks until the faces are ready (no FOUT in the MP4).

import { loadFont as loadDisplay } from "@remotion/google-fonts/BricolageGrotesque";
import { loadFont as loadBody } from "@remotion/google-fonts/HankenGrotesk";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";

export const displayFont = loadDisplay("normal", {
  weights: ["600", "700"],
  subsets: ["latin"],
}).fontFamily;

export const bodyFont = loadBody("normal", {
  weights: ["400", "500", "600", "700"],
  subsets: ["latin"],
}).fontFamily;

export const monoFont = loadMono("normal", {
  weights: ["400", "500"],
  subsets: ["latin"],
}).fontFamily;
