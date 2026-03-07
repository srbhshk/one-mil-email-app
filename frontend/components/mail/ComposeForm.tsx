"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useUIStore } from "@/lib/store/ui-store";
import { useSendEmail } from "@/lib/hooks/use-emails";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { X, Send, Loader2 } from "lucide-react";

const composeSchema = z.object({
  to: z.string().min(1, "Recipient is required"),
  cc: z.string().optional(),
  subject: z.string().min(1, "Subject is required"),
  body: z.string().min(1, "Message body is required"),
});

type ComposeFormValues = z.infer<typeof composeSchema>;

export function ComposeForm() {
  const { state, closeCompose } = useUIStore();
  const { composeState } = state;
  const sendMutation = useSendEmail();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ComposeFormValues>({
    resolver: zodResolver(composeSchema),
    defaultValues: {
      to: composeState?.to ?? "",
      cc: composeState?.cc ?? "",
      subject: composeState?.subject ?? "",
      body: composeState?.body ?? "",
    },
  });

  // When AI fills in the form, reset with new values
  useEffect(() => {
    if (composeState) {
      reset({
        to: composeState.to,
        cc: composeState.cc ?? "",
        subject: composeState.subject,
        body: composeState.body,
      });
    }
  }, [composeState, reset]);

  const onSubmit = async (values: ComposeFormValues) => {
    const toList = values.to
      .split(/[,;]/)
      .map((e) => e.trim())
      .filter(Boolean);
    const ccList = values.cc
      ? values.cc
          .split(/[,;]/)
          .map((e) => e.trim())
          .filter(Boolean)
      : [];

    await sendMutation.mutateAsync({
      to: toList,
      cc: ccList,
      subject: values.subject,
      body: values.body,
      reply_to_gmail_id: composeState?.reply_to_gmail_id,
      thread_id: composeState?.thread_id,
    });

    closeCompose();
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3">
        <h2 className="font-semibold text-gray-900">
          {composeState?.reply_to_gmail_id ? "Reply" : "New Message"}
        </h2>
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8 text-gray-400"
          onClick={closeCompose}
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {/* Form */}
      <form
        onSubmit={handleSubmit(onSubmit)}
        className="flex flex-1 flex-col overflow-hidden"
      >
        <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
          {/* To */}
          <div className="space-y-1">
            <Label htmlFor="to">To</Label>
            <Input
              id="to"
              placeholder="recipient@example.com"
              {...register("to")}
              className={errors.to ? "border-red-300" : ""}
            />
            {errors.to && (
              <p className="text-xs text-red-500">{errors.to.message}</p>
            )}
          </div>

          {/* CC */}
          <div className="space-y-1">
            <Label htmlFor="cc">CC (optional)</Label>
            <Input id="cc" placeholder="cc@example.com" {...register("cc")} />
          </div>

          {/* Subject */}
          <div className="space-y-1">
            <Label htmlFor="subject">Subject</Label>
            <Input
              id="subject"
              placeholder="Email subject"
              {...register("subject")}
              className={errors.subject ? "border-red-300" : ""}
            />
            {errors.subject && (
              <p className="text-xs text-red-500">{errors.subject.message}</p>
            )}
          </div>

          {/* Body */}
          <div className="flex flex-1 flex-col space-y-1">
            <Label htmlFor="body">Message</Label>
            <Textarea
              id="body"
              placeholder="Write your message..."
              className={`min-h-[300px] flex-1 resize-none ${errors.body ? "border-red-300" : ""}`}
              {...register("body")}
            />
            {errors.body && (
              <p className="text-xs text-red-500">{errors.body.message}</p>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-gray-100 px-4 py-3">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="text-gray-400"
            onClick={closeCompose}
          >
            Discard
          </Button>
          <Button
            type="submit"
            className="gap-2"
            disabled={sendMutation.isPending}
          >
            {sendMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            Send
          </Button>
        </div>
      </form>
    </div>
  );
}
