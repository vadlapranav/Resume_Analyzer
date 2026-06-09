import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  variable: "--font-geist-sans",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "ResumeAI — ATS Resume Optimizer",
  description:
    "AI-powered resume optimization platform. Get ATS scores, keyword gap analysis, recruiter and hiring manager simulations, and smart resume rewrites to maximize your interview probability.",
  keywords: [
    "resume optimizer",
    "ATS score",
    "resume analyzer",
    "keyword gap",
    "interview probability",
    "AI resume",
  ],
  openGraph: {
    title: "ResumeAI — ATS Resume Optimizer",
    description:
      "Upload your resume, paste a job description, and let AI optimize your resume for maximum ATS compatibility.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} h-full antialiased dark`}>
      <body className="min-h-full flex flex-col" suppressHydrationWarning>
        {children}
      </body>
    </html>
  );
}
