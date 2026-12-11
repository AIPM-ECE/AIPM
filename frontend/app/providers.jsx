"use client";
import { AppProvider, useApp } from "@/lib/store";

function Toast() {
  const { toastMsg } = useApp();
  return <div id="toast" role="status" aria-live="polite" className={toastMsg ? "show" : ""}>{toastMsg}</div>;
}

export default function Providers({ children }) {
  return (
    <AppProvider>
      <div id="app">{children}</div>
      <Toast />
    </AppProvider>
  );
}
