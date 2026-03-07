import { useQuery } from "@tanstack/react-query";
import { authApi } from "@/lib/api-client";

export const authKeys = {
  me: ["auth", "me"] as const,
};

export function useAuth() {
  return useQuery({
    queryKey: authKeys.me,
    queryFn: () => authApi.getMe(),
    retry: false,
    staleTime: 5 * 60_000,
  });
}
