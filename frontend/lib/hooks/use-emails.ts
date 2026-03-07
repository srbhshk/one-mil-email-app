import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { emailsApi } from "@/lib/api-client";
import type { ComposeEmailRequest, EmailFilters } from "@/lib/types";
import { toast } from "sonner";

export const emailKeys = {
  all: ["emails"] as const,
  list: (filters: EmailFilters) => ["emails", "list", filters] as const,
  detail: (id: string) => ["emails", "detail", id] as const,
  search: (q: string) => ["emails", "search", q] as const,
};

export function useEmails(filters: EmailFilters) {
  return useQuery({
    queryKey: emailKeys.list(filters),
    queryFn: () => emailsApi.list(filters),
    staleTime: 30_000,
  });
}

export function useEmail(id: string | null) {
  return useQuery({
    queryKey: emailKeys.detail(id ?? ""),
    queryFn: () => emailsApi.get(id!),
    enabled: !!id,
    staleTime: 60_000,
  });
}

export function useSearchEmails(q: string) {
  return useQuery({
    queryKey: emailKeys.search(q),
    queryFn: () => emailsApi.search(q),
    enabled: q.length > 0,
    staleTime: 30_000,
  });
}

export function useSendEmail() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ComposeEmailRequest) => emailsApi.send(data),
    onSuccess: () => {
      toast.success("Email sent successfully");
      queryClient.invalidateQueries({ queryKey: emailKeys.all });
    },
    onError: (err: Error) => {
      toast.error(`Failed to send email: ${err.message}`);
    },
  });
}

export function useSyncEmails() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (full: boolean) => emailsApi.sync(full),
    onSuccess: (data) => {
      if (data.synced > 0) {
        toast.success(
          `Synced ${data.synced} new email${data.synced !== 1 ? "s" : ""}`,
        );
        queryClient.invalidateQueries({ queryKey: emailKeys.all });
      }
    },
    onError: (err: Error) => {
      toast.error(`Sync failed: ${err.message}`);
    },
  });
}
