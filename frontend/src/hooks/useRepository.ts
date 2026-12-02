import { createContext, useContext } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { request } from "../services/api";

export const RepoContext = createContext("0");

export function useRepoQuery<T>(endpoint: string, enabled = true) {
  const repo = useContext(RepoContext);
  return useQuery({
    queryKey: [repo, endpoint],
    queryFn: () => request<T>(endpoint, repo),
    enabled,
    refetchInterval: 4000,
  });
}

export function useAction() {
  const repo = useContext(RepoContext);
  const cache = useQueryClient();
  return useMutation({
    mutationFn: ({
      endpoint,
      body,
      method,
    }: {
      endpoint: string;
      body?: unknown;
      method?: string;
    }) => request(endpoint, repo, body, method),
    onSuccess: () => cache.invalidateQueries(),
  });
}
