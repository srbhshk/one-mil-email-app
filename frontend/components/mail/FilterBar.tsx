"use client";

import { useUIStore } from "@/lib/store/ui-store";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import type { EmailFilters } from "@/lib/types";
import { Search, X, Filter } from "lucide-react";
import { useState, useCallback } from "react";
import { cn } from "@/lib/utils";

export function FilterBar() {
  const { state, setFilters } = useUIStore();
  const [showAdvanced, setShowAdvanced] = useState(false);

  const filters = state.filters;

  const handleKeywordChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setFilters({ keyword: e.target.value || undefined });
    },
    [setFilters],
  );

  const handleSenderChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setFilters({ sender: e.target.value || undefined });
    },
    [setFilters],
  );

  const handleDateFromChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setFilters({ date_from: e.target.value || undefined });
    },
    [setFilters],
  );

  const handleDateToChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setFilters({ date_to: e.target.value || undefined });
    },
    [setFilters],
  );

  const handleReadFilter = useCallback(
    (value: boolean | undefined) => {
      setFilters({ is_read: value });
    },
    [setFilters],
  );

  const clearFilters = useCallback(() => {
    setFilters({
      keyword: undefined,
      sender: undefined,
      is_read: undefined,
      date_from: undefined,
      date_to: undefined,
    });
    setShowAdvanced(false);
  }, [setFilters]);

  const hasActiveFilters =
    filters.keyword ||
    filters.sender ||
    filters.is_read !== undefined ||
    filters.date_from ||
    filters.date_to;

  return (
    <div className="border-b border-gray-100 bg-white px-4 py-2">
      {/* Main search row */}
      <div className="flex items-center gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <Input
            placeholder="Search emails..."
            className="pl-8"
            value={filters.keyword ?? ""}
            onChange={handleKeywordChange}
          />
        </div>
        <Button
          variant="outline"
          size="sm"
          className={cn(
            "gap-1.5",
            showAdvanced && "bg-blue-50 border-blue-200 text-blue-700",
          )}
          onClick={() => setShowAdvanced((v) => !v)}
        >
          <Filter className="h-3.5 w-3.5" />
          Filters
          {hasActiveFilters && (
            <span className="flex h-4 w-4 items-center justify-center rounded-full bg-blue-600 text-[10px] text-white">
              !
            </span>
          )}
        </Button>
        {hasActiveFilters && (
          <Button
            variant="ghost"
            size="sm"
            className="gap-1 text-gray-400 hover:text-gray-600"
            onClick={clearFilters}
          >
            <X className="h-3.5 w-3.5" />
            Clear
          </Button>
        )}
      </div>

      {/* Advanced filters */}
      {showAdvanced && (
        <div className="mt-2 grid grid-cols-2 gap-2 rounded-lg bg-gray-50 p-3 lg:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-gray-500">
              From
            </label>
            <Input
              placeholder="sender@example.com"
              className="h-8 text-xs"
              value={filters.sender ?? ""}
              onChange={handleSenderChange}
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-gray-500">
              Status
            </label>
            <div className="flex gap-1">
              {[
                { label: "All", value: undefined },
                { label: "Unread", value: false },
                { label: "Read", value: true },
              ].map((opt) => (
                <button
                  key={opt.label}
                  onClick={() => handleReadFilter(opt.value)}
                  className={cn(
                    "rounded px-2 py-1 text-xs font-medium transition-colors",
                    filters.is_read === opt.value
                      ? "bg-blue-600 text-white"
                      : "bg-white text-gray-600 hover:bg-gray-100",
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-gray-500">
              From date
            </label>
            <Input
              type="date"
              className="h-8 text-xs"
              value={filters.date_from ? filters.date_from.split("T")[0] : ""}
              onChange={handleDateFromChange}
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-gray-500">
              To date
            </label>
            <Input
              type="date"
              className="h-8 text-xs"
              value={filters.date_to ? filters.date_to.split("T")[0] : ""}
              onChange={handleDateToChange}
            />
          </div>
        </div>
      )}
    </div>
  );
}
