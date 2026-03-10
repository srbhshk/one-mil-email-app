"use client";

import { useEffect, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { emailKeys } from "./use-emails";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export function useMailWebSocket(accessToken: string | null) {
  const queryClient = useQueryClient();
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const isUnmounted = useRef(false);
  // connectRef holds the latest connect function so ws.onclose can call it
  // without triggering the no-use-before-define lint rule
  const connectRef = useRef<(() => void) | null>(null);

  const connect = useCallback(() => {
    if (!accessToken || isUnmounted.current) return;

    const ws = new WebSocket(`${WS_BASE}/ws/mail/${accessToken}`);
    wsRef.current = ws;

    ws.onopen = () => {
      // Start keepalive ping every 30s
      const pingInterval = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send("ping");
        }
      }, 30_000);
      (
        ws as WebSocket & { _pingInterval?: ReturnType<typeof setInterval> }
      )._pingInterval = pingInterval;
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data as string) as {
          type: string;
          count?: number;
        };
        if (data.type === "new_emails" && data.count) {
          toast.info(
            `${data.count} new email${data.count !== 1 ? "s" : ""} arrived`,
          );
          queryClient.invalidateQueries({ queryKey: emailKeys.all });
        }
      } catch {
        // ignore non-JSON messages (pong)
      }
    };

    ws.onclose = () => {
      const ws_ = ws as WebSocket & {
        _pingInterval?: ReturnType<typeof setInterval>;
      };
      if (ws_._pingInterval) clearInterval(ws_._pingInterval);
      if (!isUnmounted.current) {
        // Reconnect after 5s via ref to avoid stale closure
        reconnectTimer.current = setTimeout(() => {
          connectRef.current?.();
        }, 5_000);
      }
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [accessToken, queryClient]);

  useEffect(() => {
    // Keep connectRef in sync with the latest connect function
    connectRef.current = connect;
    isUnmounted.current = false;
    connect();
    return () => {
      isUnmounted.current = true;
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);
}
