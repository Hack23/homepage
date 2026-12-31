"use strict";

const Module = require("node:module");
const path = require("node:path");
const { Readable } = require("node:stream");

// HTMLHint 1.9.2 expects globStream, which glob 15 removed.
const htmlHintCliSuffix = path.join(
  "node_modules",
  "htmlhint",
  "dist",
  "cli",
  "htmlhint.js",
);
const originalLoad = Module._load;

Module._load = function loadWithGlobStreamCompat(request, parent, isMain) {
  const loaded = originalLoad.call(this, request, parent, isMain);
  if (
    request !== "glob" ||
    !parent?.filename.endsWith(`${path.sep}${htmlHintCliSuffix}`) ||
    typeof loaded.globStream === "function"
  ) {
    return loaded;
  }

  if (typeof loaded.globIterate !== "function") {
    throw new TypeError("The installed glob package does not expose globIterate");
  }

  return {
    ...loaded,
    globStream: (pattern, options) =>
      Readable.from(loaded.globIterate(pattern, options)),
  };
};
