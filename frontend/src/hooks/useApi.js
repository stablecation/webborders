import { useQuery } from "@tanstack/react-query";
import { fetchJson } from "@/lib/api";

export function useApi(path, params, options = {}) {
  return useQuery({
    queryKey: [path, params || null],
    queryFn: () => fetchJson(path, params),
    ...options,
  });
}
