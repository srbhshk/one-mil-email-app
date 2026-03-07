"use client";

import { useState } from "react";
import { useUIStore } from "@/lib/store/ui-store";
import { Sidebar } from "./Sidebar";
import { FilterBar } from "./FilterBar";
import { EmailList } from "./EmailList";
import { EmailDetail } from "./EmailDetail";
import { ComposeForm } from "./ComposeForm";
import { AssistantPanel } from "@/components/assistant/AssistantPanel";
import { Button } from "@/components/ui/button";
import { useMailWebSocket } from "@/lib/hooks/use-websocket";
import { useEmail } from "@/lib/hooks/use-emails";
import type { User, EmailListItem } from "@/lib/types";
import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

interface MailAppProps {
  user: User;
}

export function MailApp({ user }: MailAppProps) {
  const { state } = useUIStore();
  const [assistantOpen, setAssistantOpen] = useState(false);

  // WebSocket for real-time updates (token from cookie — pass null for now,
  // the WS hook handles graceful no-op when null)
  useMailWebSocket(null);

  // Get the currently open email for context passing to assistant
  const { data: openEmail } = useEmail(
    state.currentView === "email_detail" ? state.openEmailId : null,
  );

  // Build EmailListItem from full Email for context
  const openEmailItem: EmailListItem | null = openEmail
    ? {
        id: openEmail.id,
        gmail_id: openEmail.gmail_id,
        thread_id: openEmail.thread_id,
        folder: openEmail.folder,
        subject: openEmail.subject,
        sender: openEmail.sender,
        snippet: openEmail.snippet,
        is_read: openEmail.is_read,
        is_starred: openEmail.is_starred,
        date: openEmail.date,
      }
    : null;

  const showEmailList =
    state.currentView === "inbox" ||
    state.currentView === "sent" ||
    state.currentView === "email_detail";

  return (
    <div className="flex h-full overflow-hidden">
      {/* Sidebar */}
      <Sidebar user={user} />

      {/* Main content area */}
      <div className="flex flex-1 overflow-hidden">
        {/* Email list panel */}
        {showEmailList && (
          <div
            className={cn(
              "flex flex-col border-r border-gray-200 bg-white",
              state.currentView === "email_detail" ? "w-72 shrink-0" : "flex-1",
            )}
          >
            <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3">
              <h2 className="font-semibold text-gray-900 capitalize">
                {state.currentView === "email_detail"
                  ? state.filters.folder
                  : state.currentView}
              </h2>
            </div>
            <FilterBar />
            <EmailList />
          </div>
        )}

        {/* Detail / Compose panel */}
        {state.currentView === "email_detail" && state.openEmailId && (
          <div className="flex flex-1 flex-col overflow-hidden bg-white">
            <EmailDetail emailId={state.openEmailId} />
          </div>
        )}

        {state.currentView === "compose" && (
          <div className="flex flex-1 flex-col overflow-hidden bg-white">
            <ComposeForm />
          </div>
        )}

        {/* Empty state when no email selected */}
        {state.currentView === "inbox" ||
        state.currentView === "sent" ? null : state.currentView ===
            "email_detail" && !state.openEmailId ? (
          <div className="flex flex-1 items-center justify-center text-gray-400">
            <p className="text-sm">Select an email to read</p>
          </div>
        ) : null}
      </div>

      {/* AI Assistant panel */}
      <AssistantPanel
        isOpen={assistantOpen}
        onClose={() => setAssistantOpen(false)}
        openEmailItem={openEmailItem}
      />

      {/* Assistant toggle button */}
      {!assistantOpen && (
        <Button
          onClick={() => setAssistantOpen(true)}
          className="fixed bottom-6 right-6 h-12 w-12 rounded-full shadow-lg bg-gradient-to-br from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 p-0"
          title="Open AI Assistant"
        >
          <Sparkles className="h-5 w-5" />
        </Button>
      )}

      {/* Notification banner from AI */}
      {state.notification && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 rounded-lg bg-gray-900 px-4 py-2 text-sm text-white shadow-lg">
          {state.notification}
        </div>
      )}
    </div>
  );
}
