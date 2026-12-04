import "./globals.css";
import { AuthProvider } from "@/lib/auth";

export const metadata = { title: "TaskFlow - Project & Team Management", description: "Manage projects, tasks and teams." };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head><meta name="viewport" content="width=device-width, initial-scale=1" /></head>
      <body><AuthProvider>{children}</AuthProvider></body>
    </html>
  );
}
