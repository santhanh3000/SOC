import { Config } from "@remotion/cli/config";

// Web-friendly H.264 MP4 out of the box; JPEG frames keep render fast at high quality.
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(90);
Config.setOverwriteOutput(true);
Config.setChromiumOpenGlRenderer("angle");
