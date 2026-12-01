import type { Metadata } from "next";
import { Archivo, Inter, JetBrains_Mono } from "next/font/google";
import SiteFooter from "../components/layout/SiteFooter";
import SiteHeader from "../components/layout/SiteHeader";
import { AnalysisProvider } from "../context/AnalysisContext";
import "./globals.css";

const archivo = Archivo({
  subsets: ["latin"],
  weight: ["800", "900"],
  variable: "--font-display",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "700"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "VERITAS — Deepfake Forensic Studio",
  description:
    "Two-stage client-side metadata/signal forensics and neural explainability studio for image, video, and audio verification.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${inter.variable} ${jetbrainsMono.variable}`}
    >
      <body className="min-h-screen flex flex-col bg-ivory text-editorial-blue font-sans">
        <AnalysisProvider>
          <SiteHeader />
          <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-8 sm:py-10">
            {children}
          </main>
          <SiteFooter />
        </AnalysisProvider>
      </body>
    </html>
  );
}
