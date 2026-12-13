"use client";
import { AppProvider, useApp } from "@/lib/store";
import Loader from "@/components/Loader";

function Toast() {
  const { toastMsg } = useApp();
  return <div id="toast" role="status" aria-live="polite" className={toastMsg ? "show" : ""}>{toastMsg}</div>;
}

export default function Providers({ children }) {
  return (
    <AppProvider>
      <div id="app">{children}</div>
      <Toast />
      <Loader />
    </AppProvider>
  );
}
