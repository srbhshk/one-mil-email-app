"use client";

import { cn } from "@/lib/utils";
import { useUIStore } from "@/lib/store/ui-store";
import { Button } from "@/components/ui/button";
import { authApi } from "@/lib/api-client";
import { useQueryClient } from "@tanstack/react-query";
import { authKeys } from "@/lib/hooks/use-auth";
import type { User } from "@/lib/types";
import { Inbox, Send, PenSquare, LogOut, Mail, RefreshCw } from "lucide-react";
import { useSyncEmails } from "@/lib/hooks/use-emails";

interface SidebarProps {
  user: User;
}

export function Sidebar({ user }: SidebarProps) {
  const { state, navigate, openCompose } = useUIStore();
  const queryClient = useQueryClient();
  const syncMutation = useSyncEmails();

  const handleLogout = async () => {
    await authApi.logout();
    queryClient.invalidateQueries({ queryKey: authKeys.me });
  };

  const navItems = [
    {
      id: "inbox" as const,
      label: "Inbox",
      icon: Inbox,
      onClick: () => navigate("inbox"),
    },
    {
      id: "sent" as const,
      label: "Sent",
      icon: Send,
      onClick: () => navigate("sent"),
    },
  ];

  return (
    <aside className="flex h-full w-56 flex-col border-r border-gray-200 bg-white">
      {/* Logo */}
      <div className="flex items-center gap-2 border-b border-gray-100 px-4 py-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600">
          <Mail className="h-4 w-4 text-white" />
        </div>
        <span className="font-semibold text-gray-900">Mail</span>
      </div>

      {/* Compose button */}
      <div className="px-3 py-3">
        <Button
          onClick={() => openCompose({ to: "", cc: "", subject: "", body: "" })}
          className="w-full gap-2"
          size="sm"
        >
          <PenSquare className="h-4 w-4" />
          Compose
        </Button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 px-2">
        {navItems.map((item) => {
          const isActive =
            state.currentView === item.id ||
            (item.id === "inbox" && state.currentView === "email_detail");
          return (
            <button
              key={item.id}
              onClick={item.onClick}
              className={cn(
                "flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "bg-blue-50 text-blue-700"
                  : "text-gray-600 hover:bg-gray-50 hover:text-gray-900",
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </button>
          );
        })}
      </nav>

      {/* Sync button */}
      <div className="px-3 py-2">
        <Button
          variant="ghost"
          size="sm"
          className="w-full gap-2 text-gray-500"
          onClick={() => syncMutation.mutate(false)}
          disabled={syncMutation.isPending}
        >
          <RefreshCw
            className={cn("h-4 w-4", syncMutation.isPending && "animate-spin")}
          />
          Sync
        </Button>
      </div>

      {/* User profile */}
      <div className="border-t border-gray-100 p-3">
        <div className="flex items-center gap-2">
          {user.picture ? (
            <img
              src={user.picture}
              alt={user.name}
              className="h-8 w-8 rounded-full"
            />
          ) : (
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-100 text-xs font-semibold text-blue-700">
              {user.name.charAt(0).toUpperCase()}
            </div>
          )}
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-medium text-gray-900">
              {user.name}
            </p>
            <p className="truncate text-xs text-gray-400">{user.email}</p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7 shrink-0 text-gray-400 hover:text-gray-600"
            onClick={handleLogout}
            title="Sign out"
          >
            <LogOut className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>
    </aside>
  );
}
