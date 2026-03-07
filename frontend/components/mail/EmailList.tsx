"use client";

import { useUIStore } from "@/lib/store/ui-store";
import { useEmails } from "@/lib/hooks/use-emails";
import type { EmailListItem } from "@/lib/types";
import { cn } from "@/lib/utils";
import { format, isToday, isYesterday } from "date-fns";
import {
  Loader2,
  Inbox,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { Button } from "@/components/ui/button";

function formatEmailDate(dateStr: string): string {
  const date = new Date(dateStr);
  if (isToday(date)) return format(date, "h:mm a");
  if (isYesterday(date)) return "Yesterday";
  return format(date, "MMM d");
}

interface EmailRowProps {
  email: EmailListItem;
  isSelected: boolean;
  onClick: () => void;
}

function EmailRow({ email, isSelected, onClick }: EmailRowProps) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex w-full flex-col gap-1 border-b border-gray-100 px-4 py-3 text-left transition-colors hover:bg-gray-50",
        isSelected && "bg-blue-50 hover:bg-blue-50",
        !email.is_read && "bg-white",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <span
          className={cn(
            "truncate text-sm",
            !email.is_read
              ? "font-semibold text-gray-900"
              : "font-medium text-gray-700",
          )}
        >
          {email.sender.name ?? email.sender.email}
        </span>
        <span className="shrink-0 text-xs text-gray-400">
          {formatEmailDate(email.date)}
        </span>
      </div>
      <div className="flex items-center gap-2">
        {!email.is_read && (
          <span className="h-2 w-2 shrink-0 rounded-full bg-blue-500" />
        )}
        <span
          className={cn(
            "truncate text-sm",
            !email.is_read ? "font-medium text-gray-800" : "text-gray-600",
          )}
        >
          {email.subject || "(no subject)"}
        </span>
      </div>
      <p className="truncate text-xs text-gray-400">{email.snippet}</p>
    </button>
  );
}

export function EmailList() {
  const { state, navigate, setFilters } = useUIStore();
  const { filters, currentView, openEmailId, searchResults } = state;

  // If AI provided search results, show those instead
  const effectiveFilters = {
    ...filters,
    folder: currentView === "sent" ? ("sent" as const) : ("inbox" as const),
  };

  const { data, isLoading, error } = useEmails(effectiveFilters);

  const emails = searchResults ?? data?.emails ?? [];
  const total = searchResults ? searchResults.length : (data?.total ?? 0);
  const totalPages = searchResults ? 1 : (data?.total_pages ?? 1);
  const currentPage = filters.page ?? 1;

  const handleEmailClick = (email: EmailListItem) => {
    navigate("email_detail", email.id);
  };

  if (isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-blue-500" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-2 text-gray-400">
        <AlertCircle className="h-8 w-8" />
        <p className="text-sm">Failed to load emails</p>
      </div>
    );
  }

  if (emails.length === 0) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-2 text-gray-400">
        <Inbox className="h-10 w-10" />
        <p className="text-sm font-medium">No emails found</p>
        <p className="text-xs">
          {filters.keyword || filters.sender
            ? "Try adjusting your filters"
            : "Your inbox is empty"}
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-gray-100 px-4 py-2">
        <span className="text-xs text-gray-400">
          {searchResults
            ? `${total} search result${total !== 1 ? "s" : ""}`
            : `${total} email${total !== 1 ? "s" : ""}`}
        </span>
        {!searchResults && totalPages > 1 && (
          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6"
              disabled={currentPage <= 1}
              onClick={() => setFilters({ page: currentPage - 1 })}
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </Button>
            <span className="text-xs text-gray-400">
              {currentPage}/{totalPages}
            </span>
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6"
              disabled={currentPage >= totalPages}
              onClick={() => setFilters({ page: currentPage + 1 })}
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </Button>
          </div>
        )}
      </div>

      {/* Email rows */}
      <div className="flex-1 overflow-y-auto">
        {emails.map((email) => (
          <EmailRow
            key={email.id}
            email={email}
            isSelected={openEmailId === email.id}
            onClick={() => handleEmailClick(email)}
          />
        ))}
      </div>
    </div>
  );
}
