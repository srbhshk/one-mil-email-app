"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { authKeys } from "@/lib/hooks/use-auth";
import { Loader2 } from "lucide-react";

export default function AuthSuccessPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  useEffect(() => {
    // Invalidate auth cache so the home page re-fetches the user
    queryClient.invalidateQueries({ queryKey: authKeys.me });
    // Trigger initial email sync
    fetch("/api/v1/emails/sync?full=true", {
      method: "POST",
      credentials: "include",
    }).catch(() => {
      // Non-critical — sync will happen on next load
    });
    router.replace("/");
  }, [queryClient, router]);

  return (
    <div className="flex h-full items-center justify-center">
      <div className="flex flex-col items-center gap-3">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
        <p className="text-sm text-gray-500">Signing you in...</p>
      </div>
    </div>
  );
}
