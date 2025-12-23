import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'Coding Duel - 1v1 Coding Battles',
  description: 'Challenge opponents in real-time coding duels. Fast, competitive, and fun!',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="min-h-screen bg-gradient-to-br from-game-dark to-game-darker">
          {children}
        </div>
      </body>
    </html>
  )
}
