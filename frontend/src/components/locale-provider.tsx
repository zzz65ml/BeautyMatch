"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useSyncExternalStore,
  type ReactNode,
} from "react";

import type { Locale } from "@/lib/analysis";

type LocaleContextValue = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
};

const LocaleContext = createContext<LocaleContextValue | null>(null);

const localeListeners = new Set<() => void>();

function subscribeToLocale(listener: () => void) {
  localeListeners.add(listener);
  return () => {
    localeListeners.delete(listener);
  };
}

function getLocaleSnapshot(): Locale {
  const storedLocale = document.cookie
    .split("; ")
    .find((cookie) => cookie.startsWith("beautymatch_locale="))
    ?.split("=")[1];
  return storedLocale === "zh" ? "zh" : "en";
}

function getServerLocaleSnapshot(): Locale {
  return "en";
}

export function LocaleProvider({
  children,
}: {
  children: ReactNode;
}) {
  const locale = useSyncExternalStore(
    subscribeToLocale,
    getLocaleSnapshot,
    getServerLocaleSnapshot,
  );

  useEffect(() => {
    document.documentElement.lang = locale === "zh" ? "zh-CN" : "en";
  }, [locale]);

  const setLocale = useCallback((nextLocale: Locale) => {
    document.cookie = `beautymatch_locale=${nextLocale}; Max-Age=31536000; Path=/; SameSite=Lax`;
    document.documentElement.lang = nextLocale === "zh" ? "zh-CN" : "en";
    localeListeners.forEach((listener) => listener());
  }, []);

  return (
    <LocaleContext.Provider value={{ locale, setLocale }}>
      {children}
    </LocaleContext.Provider>
  );
}

export function useLocale(): LocaleContextValue {
  const value = useContext(LocaleContext);
  if (!value) {
    throw new Error("useLocale must be used within LocaleProvider.");
  }
  return value;
}
