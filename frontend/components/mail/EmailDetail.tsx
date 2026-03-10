"use client";

import DOMPurify from "dompurify";
import { useEmail } from "@/lib/hooks/use-emails";
import { useUIStore } from "@/lib/store/ui-store";
import { Button } from "@/components/ui/button";
import { format } from "date-fns";
import { ArrowLeft, Reply, Loader2, AlertCircle, User } from "lucide-react";
import type { Email } from "@/lib/types";

interface EmailDetailProps {
  emailId: string;
}

export function EmailDetail({ emailId }: EmailDetailProps) {
  const { data: email, isLoading, error } = useEmail(emailId);
  const { navigate, openCompose } = useUIStore();

  if (isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-blue-500" />
      </div>
    );
  }

  if (error || !email) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-2 text-gray-400">
        <AlertCircle className="h-8 w-8" />
        <p className="text-sm">Email not found</p>
        <Button variant="ghost" size="sm" onClick={() => navigate("inbox")}>
          Back to inbox
        </Button>
      </div>
    );
  }

  const handleReply = () => {
    openCompose({
      to: email.sender.email,
      cc: "",
      subject: `Re: ${email.subject}`,
      body: "",
      reply_to_gmail_id: email.gmail_id,
      thread_id: email.thread_id,
    });
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center gap-2 border-b border-gray-100 px-4 py-2">
        <Button
          variant="ghost"
          size="sm"
          className="gap-1.5 text-gray-500"
          onClick={() => navigate("inbox")}
        >
          <ArrowLeft className="h-4 w-4" />
          Back
        </Button>
        <div className="flex-1" />
        <Button
          variant="outline"
          size="sm"
          className="gap-1.5"
          onClick={handleReply}
        >
          <Reply className="h-4 w-4" />
          Reply
        </Button>
      </div>

      {/* Email content */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        {/* Subject */}
        <h1 className="mb-4 text-xl font-semibold text-gray-900">
          {email.subject || "(no subject)"}
        </h1>

        {/* Metadata */}
        <div className="mb-6 rounded-lg border border-gray-100 bg-gray-50 p-4">
          <div className="flex items-start gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-blue-100">
              <User className="h-4 w-4 text-blue-600" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <span className="font-medium text-gray-900">
                    {email.sender.name ?? email.sender.email}
                  </span>
                  {email.sender.name && (
                    <span className="ml-1 text-sm text-gray-400">
                      &lt;{email.sender.email}&gt;
                    </span>
                  )}
                </div>
                <span className="shrink-0 text-sm text-gray-400">
                  {format(new Date(email.date), "MMM d, yyyy 'at' h:mm a")}
                </span>
              </div>
              {email.recipients.length > 0 && (
                <p className="mt-0.5 text-sm text-gray-500">
                  To:{" "}
                  {email.recipients.map((r) => r.name ?? r.email).join(", ")}
                </p>
              )}
              {email.cc.length > 0 && (
                <p className="mt-0.5 text-sm text-gray-500">
                  CC: {email.cc.map((r) => r.name ?? r.email).join(", ")}
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Body */}
        <div className="prose prose-sm max-w-none">
          {email.body_html ? (
            <div
              className="text-gray-800"
              dangerouslySetInnerHTML={{
                __html: DOMPurify.sanitize(email.body_html, {
                  USE_PROFILES: { html: true },
                  FORBID_TAGS: [
                    "script",
                    "style",
                    "iframe",
                    "object",
                    "embed",
                    "form",
                  ],
                  FORBID_ATTR: [
                    "onerror",
                    "onload",
                    "onclick",
                    "onmouseover",
                    "onfocus",
                    "onblur",
                  ],
                }),
              }}
            />
          ) : (
            <pre className="whitespace-pre-wrap font-sans text-sm text-gray-800">
              {email.body_text || "(no content)"}
            </pre>
          )}
        </div>
      </div>

      {/* Quick reply bar */}
      <div className="border-t border-gray-100 px-4 py-3">
        <Button
          variant="outline"
          className="w-full justify-start gap-2 text-gray-400 hover:text-gray-600"
          onClick={handleReply}
        >
          <Reply className="h-4 w-4" />
          Reply to {email.sender.name ?? email.sender.email}...
        </Button>
      </div>
    </div>
  );
}
