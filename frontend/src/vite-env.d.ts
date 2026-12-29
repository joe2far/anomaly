/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "1" in the static GitHub Pages build (`npm run build:static`, mode "static"). */
  readonly VITE_STATIC?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
