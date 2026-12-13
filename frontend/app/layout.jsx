import "./globals.css";
import Providers from "./providers";
import { NO_FLASH_SCRIPT } from "@/lib/theme";

export const metadata = {
  title: "AIPM · Assistant de gestion de projet",
  description: "Assistant IA de gestion de projet de l'ECE : réponses sourcées, étiquetées, avec refus si la source manque.",
  icons: {
    // Logo Lumière (A + coche) : SVG net à toutes les tailles, PNG pour Safari
    icon: [
      { url: "/icon-aipm.svg", type: "image/svg+xml" },
      { url: "/icon-aipm-32.png", sizes: "32x32", type: "image/png" },
    ],
    apple: "/icon-aipm-180.png",
  },
};

export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }) {
  return (
    <html lang="fr" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: NO_FLASH_SCRIPT }} />
      </head>
      <body suppressHydrationWarning>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
