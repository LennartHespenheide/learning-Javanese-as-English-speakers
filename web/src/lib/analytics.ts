/**
 * Analytics hook. No provider is chosen yet ("decide later"), so this does nothing.
 * When one is picked (Plausible, PostHog, GA4), wire it up here only; components already call track().
 */
export function track(event: string, props?: Record<string, string | number | boolean>) {
  if (process.env.NODE_ENV === "development") {
    console.debug("[track]", event, props ?? {});
  }
}
