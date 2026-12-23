import type { Metadata } from "next";
import type { ReactNode } from "react";
import { LOOK_INIT_SCRIPT } from "../lib/look";
import "./globals.css";

export const metadata: Metadata = {
  title: "RAG-404",
  description: "Privacy-first offline RAG",
};

/**
 * Root layout for the static Next.js app.
 *
 * The inline head script applies the saved look before the page is painted.
 */
export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" data-scheme="night" data-mode="dark" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: LOOK_INIT_SCRIPT }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
