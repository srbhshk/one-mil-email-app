"use client";

/**
 * UI Store — global state for the mail app.
 * The AI assistant writes to this store via UIAction dispatch.
 * Components read from this store to render the correct view.
 */
import React, {
  createContext,
  useCallback,
  useContext,
  useReducer,
} from "react";
import type {
  ComposeFormValues,
  EmailFilters,
  EmailListItem,
  UIAction,
  UIContext,
} from "@/lib/types";

// ── State ─────────────────────────────────────────────────────────────────────

export type AppView = "inbox" | "sent" | "compose" | "email_detail";

export interface ComposeState {
  to: string;
  cc: string;
  subject: string;
  body: string;
  reply_to_gmail_id?: string;
  thread_id?: string;
  auto_send?: boolean;
}

export interface AppState {
  currentView: AppView;
  openEmailId: string | null;
  filters: EmailFilters;
  composeState: ComposeState | null;
  searchResults: EmailListItem[] | null;
  notification: string | null;
}

const initialState: AppState = {
  currentView: "inbox",
  openEmailId: null,
  filters: { folder: "inbox", page: 1, page_size: 20 },
  composeState: null,
  searchResults: null,
  notification: null,
};

// ── Actions ───────────────────────────────────────────────────────────────────

type Action =
  | { type: "NAVIGATE"; view: AppView; emailId?: string }
  | { type: "SET_FILTERS"; filters: Partial<EmailFilters> }
  | { type: "OPEN_COMPOSE"; state: ComposeState }
  | { type: "CLOSE_COMPOSE" }
  | { type: "SET_SEARCH_RESULTS"; results: EmailListItem[] }
  | { type: "CLEAR_SEARCH_RESULTS" }
  | { type: "SET_NOTIFICATION"; message: string }
  | { type: "CLEAR_NOTIFICATION" };

function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case "NAVIGATE":
      return {
        ...state,
        currentView: action.view,
        openEmailId: action.emailId ?? null,
        composeState: action.view !== "compose" ? null : state.composeState,
        searchResults: null,
      };
    case "SET_FILTERS":
      return {
        ...state,
        filters: { ...state.filters, ...action.filters, page: 1 },
        currentView: action.filters.folder === "sent" ? "sent" : "inbox",
        searchResults: null,
      };
    case "OPEN_COMPOSE":
      return { ...state, currentView: "compose", composeState: action.state };
    case "CLOSE_COMPOSE":
      return { ...state, currentView: "inbox", composeState: null };
    case "SET_SEARCH_RESULTS":
      return { ...state, searchResults: action.results };
    case "CLEAR_SEARCH_RESULTS":
      return { ...state, searchResults: null };
    case "SET_NOTIFICATION":
      return { ...state, notification: action.message };
    case "CLEAR_NOTIFICATION":
      return { ...state, notification: null };
    default:
      return state;
  }
}

// ── Context ───────────────────────────────────────────────────────────────────

interface UIStoreContextValue {
  state: AppState;
  navigate: (view: AppView, emailId?: string) => void;
  setFilters: (filters: Partial<EmailFilters>) => void;
  openCompose: (state: ComposeState) => void;
  closeCompose: () => void;
  setSearchResults: (results: EmailListItem[]) => void;
  clearSearchResults: () => void;
  dispatchUIAction: (
    action: UIAction,
    openEmail?: EmailListItem | null,
  ) => void;
  getUIContext: (openEmail?: EmailListItem | null) => UIContext;
}

const UIStoreContext = createContext<UIStoreContextValue | null>(null);

export function UIStoreProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  const navigate = useCallback((view: AppView, emailId?: string) => {
    dispatch({ type: "NAVIGATE", view, emailId });
  }, []);

  const setFilters = useCallback((filters: Partial<EmailFilters>) => {
    dispatch({ type: "SET_FILTERS", filters });
  }, []);

  const openCompose = useCallback((composeState: ComposeState) => {
    dispatch({ type: "OPEN_COMPOSE", state: composeState });
  }, []);

  const closeCompose = useCallback(() => {
    dispatch({ type: "CLOSE_COMPOSE" });
  }, []);

  const setSearchResults = useCallback((results: EmailListItem[]) => {
    dispatch({ type: "SET_SEARCH_RESULTS", results });
  }, []);

  const clearSearchResults = useCallback(() => {
    dispatch({ type: "CLEAR_SEARCH_RESULTS" });
  }, []);

  /**
   * Execute a UIAction from the AI assistant.
   * This is the bridge between Claude's tool calls and the UI.
   */
  const dispatchUIAction = useCallback(
    (action: UIAction, openEmail?: EmailListItem | null) => {
      const { action: actionType, params } = action;

      switch (actionType) {
        case "navigate": {
          const view = params.view as AppView;
          const emailId = params.email_id as string | undefined;
          dispatch({ type: "NAVIGATE", view, emailId });
          break;
        }

        case "compose": {
          const toArr = params.to as string[];
          dispatch({
            type: "OPEN_COMPOSE",
            state: {
              to: toArr.join(", "),
              cc: ((params.cc as string[]) ?? []).join(", "),
              subject: (params.subject as string) ?? "",
              body: (params.body as string) ?? "",
              reply_to_gmail_id: params.reply_to_gmail_id as string | undefined,
              thread_id: params.thread_id as string | undefined,
              auto_send: (params.auto_send as boolean) ?? false,
            },
          });
          break;
        }

        case "filter": {
          const folder = (params.folder as "inbox" | "sent") ?? "inbox";
          dispatch({
            type: "SET_FILTERS",
            filters: {
              folder,
              sender: (params.sender as string) ?? undefined,
              keyword: (params.keyword as string) ?? undefined,
              is_read:
                params.is_read !== undefined && params.is_read !== null
                  ? (params.is_read as boolean)
                  : undefined,
              date_from: (params.date_from as string) ?? undefined,
              date_to: (params.date_to as string) ?? undefined,
            },
          });
          break;
        }

        case "open_email": {
          const emailId = params.email_id as string;
          dispatch({ type: "NAVIGATE", view: "email_detail", emailId });
          // Also store search results if provided
          const results = params.search_results as EmailListItem[] | undefined;
          if (results) {
            dispatch({ type: "SET_SEARCH_RESULTS", results });
          }
          break;
        }

        case "show_search_results": {
          const results = params.results as EmailListItem[];
          dispatch({ type: "SET_SEARCH_RESULTS", results });
          break;
        }

        case "show_message": {
          dispatch({
            type: "SET_NOTIFICATION",
            message: params.message as string,
          });
          setTimeout(() => dispatch({ type: "CLEAR_NOTIFICATION" }), 5000);
          break;
        }
      }
    },
    [],
  );

  const getUIContext = useCallback(
    (openEmail?: EmailListItem | null): UIContext => {
      return {
        current_view: state.currentView,
        open_email: openEmail
          ? {
              id: openEmail.id,
              gmail_id: openEmail.gmail_id,
              thread_id: openEmail.thread_id,
              subject: openEmail.subject,
              sender: openEmail.sender,
              date: openEmail.date,
            }
          : undefined,
        active_filters: state.filters,
      };
    },
    [state.currentView, state.filters],
  );

  return (
    <UIStoreContext.Provider
      value={{
        state,
        navigate,
        setFilters,
        openCompose,
        closeCompose,
        setSearchResults,
        clearSearchResults,
        dispatchUIAction,
        getUIContext,
      }}
    >
      {children}
    </UIStoreContext.Provider>
  );
}

export function useUIStore() {
  const ctx = useContext(UIStoreContext);
  if (!ctx) throw new Error("useUIStore must be used within UIStoreProvider");
  return ctx;
}
