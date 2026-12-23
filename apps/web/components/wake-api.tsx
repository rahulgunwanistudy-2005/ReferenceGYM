"use client";

import { useEffect } from "react";
import { api } from "@/lib/api";

/** Free servers sleep. Asking on the first page starts ours while the visitor is still reading. */
export function WakeApi() {
  useEffect(() => {
    api.health().catch(() => {});
  }, []);
  return null;
}
