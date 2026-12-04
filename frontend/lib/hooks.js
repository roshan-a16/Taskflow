"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";

/** GET helper with loading / error state. Re-fetches when path or params change. */
export function useApi(path, params, enabled = true) {
  const [state, setState] = useState({ data: null, loading: enabled, error: null });
  const key = JSON.stringify([path, params]);
  const load = useCallback(async () => {
    if (!enabled) return;
    setState((s) => ({ ...s, loading: true, error: null }));
    try {
      setState({ data: await api(path, { params }), loading: false, error: null });
    } catch (error) {
      setState({ data: null, loading: false, error });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, enabled]);
  useEffect(() => { load(); }, [load]);
  return { ...state, reload: load };
}
