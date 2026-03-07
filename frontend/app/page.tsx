"use client";

import { useAuth } from "@/lib/hooks/use-auth";
import { authApi } from "@/lib/api-client";
import { MailApp } from "@/components/mail/MailApp";
import { Button } from "@/components/ui/button";
import { Mail, Loader2 } from "lucide-react";

export default function HomePage() {
  const { data: user, isLoading, error } = useAuth();

  if (isLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
      </div>
    );
  }

  if (!user || error) {
    return <LoginPage />;
  }

  return <MailApp user={user} />;
}

function LoginPage() {
  const handleLogin = async () => {
    try {
      const { auth_url } = await authApi.getLoginUrl();
      window.location.href = auth_url;
    } catch {
      // handled by toast in api client
    }
  };

  return (
    <div className="flex h-full flex-col items-center justify-center gap-8 bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="flex flex-col items-center gap-4">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-600 shadow-lg">
          <Mail className="h-8 w-8 text-white" />
        </div>
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Mail App</h1>
          <p className="mt-2 text-gray-500">
            AI-powered email client with natural language control
          </p>
        </div>
      </div>

      <div className="w-full max-w-sm rounded-2xl bg-white p-8 shadow-xl">
        <h2 className="mb-2 text-xl font-semibold text-gray-800">
          Sign in to continue
        </h2>
        <p className="mb-6 text-sm text-gray-500">
          Connect your Gmail account to get started
        </p>
        <Button
          onClick={handleLogin}
          className="w-full gap-2 bg-blue-600 hover:bg-blue-700"
          size="lg"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24">
            <path
              fill="currentColor"
              d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
            />
            <path
              fill="currentColor"
              d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
            />
            <path
              fill="currentColor"
              d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
            />
            <path
              fill="currentColor"
              d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
            />
          </svg>
          Continue with Google
        </Button>
      </div>

      <p className="text-xs text-gray-400">
        Your emails are processed securely. We only request Gmail access.
      </p>
    </div>
  );
}
