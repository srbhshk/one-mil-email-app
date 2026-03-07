"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { assistantApi } from "@/lib/api-client";
import { useUIStore } from "@/lib/store/ui-store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import type { AssistantMessage, EmailListItem } from "@/lib/types";
import { Bot, Send, Loader2, Sparkles, ChevronRight, X } from "lucide-react";
import { toast } from "sonner";
import { useEmail } from "@/lib/hooks/use-emails";

const messageSchema = z.object({
  message: z.string().min(1),
});

type MessageFormValues = z.infer<typeof messageSchema>;

const SUGGESTIONS = [
  "Show me unread emails",
  "Show emails from last 7 days",
  "Compose a new email",
  "Reply to this email",
];

interface AssistantPanelProps {
  isOpen: boolean;
  onClose: () => void;
  openEmailItem?: EmailListItem | null;
}

export function AssistantPanel({
  isOpen,
  onClose,
  openEmailItem,
}: AssistantPanelProps) {
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { dispatchUIAction, getUIContext } = useUIStore();

  const { register, handleSubmit, reset, setValue } =
    useForm<MessageFormValues>({
      resolver: zodResolver(messageSchema),
    });

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  const sendMessage = useCallback(
    async (messageText: string) => {
      if (!messageText.trim() || isLoading) return;

      const userMsg: AssistantMessage = {
        role: "user",
        content: messageText,
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsLoading(true);
      reset();

      try {
        const context = getUIContext(openEmailItem);
        const response = await assistantApi.chat(messageText, context);

        const assistantMsg: AssistantMessage = {
          role: "assistant",
          content: response.message,
          timestamp: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMsg]);

        // Execute UI actions
        for (const action of response.ui_actions) {
          dispatchUIAction(action, openEmailItem);
        }
      } catch (err) {
        toast.error("Assistant error. Please try again.");
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: "Sorry, I encountered an error. Please try again.",
            timestamp: new Date().toISOString(),
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    },
    [isLoading, reset, getUIContext, openEmailItem, dispatchUIAction],
  );

  const onSubmit = (values: MessageFormValues) => {
    sendMessage(values.message);
  };

  const handleSuggestion = (suggestion: string) => {
    sendMessage(suggestion);
  };

  if (!isOpen) return null;

  return (
    <aside className="flex h-full w-80 flex-col border-l border-gray-200 bg-white">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-purple-600">
            <Sparkles className="h-3.5 w-3.5 text-white" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-gray-900">
              AI Assistant
            </h3>
            <p className="text-xs text-gray-400">Controls your mail UI</p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7 text-gray-400"
          onClick={onClose}
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-3 py-3 space-y-3">
        {messages.length === 0 && (
          <div className="flex flex-col items-center gap-3 py-6 text-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-50 to-purple-50">
              <Bot className="h-6 w-6 text-blue-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700">
                How can I help?
              </p>
              <p className="mt-1 text-xs text-gray-400">
                I can compose emails, search, navigate, and filter — just ask.
              </p>
            </div>
            {/* Suggestions */}
            <div className="w-full space-y-1.5 mt-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => handleSuggestion(s)}
                  className="flex w-full items-center justify-between rounded-lg border border-gray-100 bg-gray-50 px-3 py-2 text-left text-xs text-gray-600 transition-colors hover:bg-blue-50 hover:border-blue-100 hover:text-blue-700"
                >
                  {s}
                  <ChevronRight className="h-3 w-3 shrink-0" />
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} />
        ))}

        {isLoading && (
          <div className="flex items-start gap-2">
            <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-purple-600">
              <Sparkles className="h-3 w-3 text-white" />
            </div>
            <div className="rounded-2xl rounded-tl-sm bg-gray-100 px-3 py-2">
              <Loader2 className="h-4 w-4 animate-spin text-gray-400" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t border-gray-100 px-3 py-3">
        <form
          onSubmit={handleSubmit(onSubmit)}
          className="flex items-center gap-2"
        >
          <Input
            placeholder="Ask me anything..."
            className="flex-1 text-sm"
            {...register("message")}
            disabled={isLoading}
          />
          <Button
            type="submit"
            size="icon"
            className="h-9 w-9 shrink-0"
            disabled={isLoading}
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </form>
      </div>
    </aside>
  );
}

function MessageBubble({ message }: { message: AssistantMessage }) {
  const isUser = message.role === "user";
  return (
    <div className={cn("flex items-start gap-2", isUser && "flex-row-reverse")}>
      {!isUser && (
        <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-purple-600">
          <Sparkles className="h-3 w-3 text-white" />
        </div>
      )}
      <div
        className={cn(
          "max-w-[85%] rounded-2xl px-3 py-2 text-sm",
          isUser
            ? "rounded-tr-sm bg-blue-600 text-white"
            : "rounded-tl-sm bg-gray-100 text-gray-800",
        )}
      >
        {message.content}
      </div>
    </div>
  );
}
