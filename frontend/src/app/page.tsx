'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

type Language = 'python' | 'java';

export default function Home() {
  const router = useRouter();
  const [guestId, setGuestId] = useState<string | null>(null);
  const [remainingMatches, setRemainingMatches] = useState<number>(2);
  const [selectedLanguage, setSelectedLanguage] = useState<Language>('python');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Check for existing guest session
    const storedGuestId = localStorage.getItem('guestId');
    if (storedGuestId) {
      fetchGuestStatus(storedGuestId);
    }
  }, []);

  const fetchGuestStatus = async (id: string) => {
    try {
      const res = await fetch(`${API_URL}/guest/status/${id}`);
      if (res.ok) {
        const data = await res.json();
        setGuestId(data.guest_id);
        setRemainingMatches(data.remaining);
      } else {
        // Invalid guest, clear storage
        localStorage.removeItem('guestId');
      }
    } catch (err) {
      console.error('Error fetching guest status:', err);
    }
  };

  const startGuest = async () => {
    try {
      const res = await fetch(`${API_URL}/guest/start`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setGuestId(data.guest_id);
        setRemainingMatches(data.remaining);
        localStorage.setItem('guestId', data.guest_id);
        return data.guest_id;
      }
    } catch (err) {
      console.error('Error starting guest:', err);
      setError('Failed to connect to server. Is the backend running?');
    }
    return null;
  };

  const handlePlayNow = async () => {
    setIsLoading(true);
    setError(null);

    let currentGuestId = guestId;

    // Create guest if needed
    if (!currentGuestId) {
      currentGuestId = await startGuest();
      if (!currentGuestId) {
        setIsLoading(false);
        return;
      }
    }

    // Check remaining matches
    if (remainingMatches <= 0) {
      router.push('/signup');
      return;
    }

    // Navigate to duel page
    router.push(`/duel?lang=${selectedLanguage}&guest=${currentGuestId}`);
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <h1 className="text-6xl font-bold mb-4 bg-gradient-to-r from-purple-400 via-pink-500 to-red-500 bg-clip-text text-transparent">
          ⚔️ Coding Duel
        </h1>
        <p className="text-xl text-gray-300 max-w-lg mx-auto">
          Challenge opponents in real-time 1v1 coding battles.
          <br />
          First to solve wins!
        </p>
      </div>

      {/* Game Card */}
      <div className="w-full max-w-md bg-slate-800/50 backdrop-blur-sm rounded-2xl p-8 border border-slate-700 shadow-2xl">
        {/* Language Selection */}
        <div className="mb-8">
          <label className="block text-sm font-medium text-gray-400 mb-3">
            Select Language
          </label>
          <div className="grid grid-cols-2 gap-4">
            <button
              onClick={() => setSelectedLanguage('python')}
              className={`p-4 rounded-xl border-2 transition-all duration-200 ${
                selectedLanguage === 'python'
                  ? 'border-purple-500 bg-purple-500/20 text-purple-300'
                  : 'border-slate-600 bg-slate-700/50 text-gray-400 hover:border-slate-500'
              }`}
            >
              <div className="text-3xl mb-2">🐍</div>
              <div className="font-semibold">Python</div>
            </button>
            <button
              onClick={() => setSelectedLanguage('java')}
              className={`p-4 rounded-xl border-2 transition-all duration-200 ${
                selectedLanguage === 'java'
                  ? 'border-orange-500 bg-orange-500/20 text-orange-300'
                  : 'border-slate-600 bg-slate-700/50 text-gray-400 hover:border-slate-500'
              }`}
            >
              <div className="text-3xl mb-2">☕</div>
              <div className="font-semibold">Java</div>
            </button>
          </div>
        </div>

        {/* Play Button */}
        <button
          onClick={handlePlayNow}
          disabled={isLoading}
          className="w-full py-4 px-6 rounded-xl font-bold text-lg transition-all duration-200 
                     bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500
                     disabled:opacity-50 disabled:cursor-not-allowed
                     shadow-lg hover:shadow-purple-500/25 hover:scale-[1.02] active:scale-[0.98]"
        >
          {isLoading ? (
            <span className="flex items-center justify-center gap-2">
              <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              Finding Opponent...
            </span>
          ) : (
            '🎮 Play Now (No Login)'
          )}
        </button>

        {/* Free Matches Counter */}
        <div className="mt-6 text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-slate-700/50 rounded-full">
            <span className="text-yellow-400">⭐</span>
            <span className="text-gray-300">
              <span className="font-bold text-white">{remainingMatches}</span> free matches remaining
            </span>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="mt-4 p-3 bg-red-500/20 border border-red-500/50 rounded-lg text-red-300 text-sm text-center">
            {error}
          </div>
        )}
      </div>

      {/* Features */}
      <div className="mt-12 grid grid-cols-1 md:grid-cols-3 gap-6 max-w-3xl">
        <div className="text-center p-4">
          <div className="text-3xl mb-2">⚡</div>
          <h3 className="font-semibold text-white mb-1">Lightning Fast</h3>
          <p className="text-sm text-gray-400">Quick micro-problems, first to solve wins</p>
        </div>
        <div className="text-center p-4">
          <div className="text-3xl mb-2">🎯</div>
          <h3 className="font-semibold text-white mb-1">Instant Match</h3>
          <p className="text-sm text-gray-400">Get matched with an opponent in seconds</p>
        </div>
        <div className="text-center p-4">
          <div className="text-3xl mb-2">🏆</div>
          <h3 className="font-semibold text-white mb-1">Compete & Win</h3>
          <p className="text-sm text-gray-400">Prove your coding skills in real-time</p>
        </div>
      </div>

      {/* Footer */}
      <footer className="mt-16 text-center text-gray-500 text-sm">
        <p>Try 2 free matches without signing up!</p>
      </footer>
    </main>
  );
}
