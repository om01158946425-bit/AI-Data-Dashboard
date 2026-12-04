import { ApiError } from "./api";

/** Maps an API failure to a translation key. */
export function errorKey(e: unknown, context: "auth" | "upload" | "other" = "other"): string {
  const s = e instanceof ApiError ? e.status : -1;
  if (s === 0) return "errors.offline";
  if (s === 402) {
    const feature = e instanceof ApiError ? e.message.replace("plan:", "") : "";
    return ["projects", "datasets", "upload_size", "export", "share", "custom_colors", "all_themes"].includes(feature) ? `errors.plan.${feature}` : "errors.plan.generic";
  }
  if (s === 401) return "errors.invalid";
  if (s === 409) return "errors.exists";
  if (s === 429) return "errors.tooMany";
  if (s === 413) return "upload.tooLarge";
  if (s === 400 && context === "upload") return "upload.unsupported";
  if (s === 422) return context === "upload" ? "upload.error" : "errors.validation";
  return "errors.generic";
}
