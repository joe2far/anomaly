// Installable-app support for the static site: service worker registration and
// the optional Android/desktop "Install app" hint (beforeinstallprompt).
// The worker itself is built by scripts/pwa.mjs from scripts/pwa-sw.js.
import { useEffect, useState } from "react";

/** Register <base>sw.js in production static builds; reload once when a new deploy takes over. */
export function registerServiceWorker(): void {
  if (!import.meta.env.PROD || !("serviceWorker" in navigator)) return;
  const base = import.meta.env.BASE_URL;
  // A page that was already controlled reloads when a newer worker activates, so a
  // long-open tab or installed app never keeps running an old shell against new files.
  const hadController = Boolean(navigator.serviceWorker.controller);
  let reloaded = false;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!hadController || reloaded) return;
    reloaded = true;
    window.location.reload();
  });
  const register = () =>
    navigator.serviceWorker
      .register(`${base}sw.js`, { scope: base, updateViaCache: "none" })
      .then((reg) => {
        // Installed apps can stay open for days: check for a new deploy on resume.
        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "visible") reg.update().catch(() => {});
        });
      })
      .catch(() => {
        /* no worker (e.g. unsupported or blocked): the site still works online */
      });
  // After page load, so precaching does not compete with the first render.
  if (document.readyState === "complete") register();
  else window.addEventListener("load", register, { once: true });
}

interface BeforeInstallPromptEvent extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

const HINT_KEY = "anomaly.installHint.v1";

function hintDismissed(): boolean {
  try {
    return window.localStorage.getItem(HINT_KEY) === "dismissed";
  } catch {
    return false;
  }
}

/**
 * The browser's install prompt, if it offered one (Chrome/Edge on Android and
 * desktop; iOS has no such event: use Share → Add to Home Screen). Null once
 * installed or dismissed (remembered in localStorage).
 */
export function useInstallPrompt(): { install: () => void; dismiss: () => void } | null {
  const [evt, setEvt] = useState<BeforeInstallPromptEvent | null>(null);
  useEffect(() => {
    if (hintDismissed()) return;
    const onPrompt = (e: Event) => {
      e.preventDefault();
      setEvt(e as BeforeInstallPromptEvent);
    };
    const onInstalled = () => setEvt(null);
    window.addEventListener("beforeinstallprompt", onPrompt);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onPrompt);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);
  if (!evt) return null;
  return {
    install: () => {
      evt.prompt().catch(() => {});
      evt.userChoice.finally(() => setEvt(null));
    },
    dismiss: () => {
      try {
        window.localStorage.setItem(HINT_KEY, "dismissed");
      } catch {
        /* private mode: hide for this page view */
      }
      setEvt(null);
    },
  };
}
