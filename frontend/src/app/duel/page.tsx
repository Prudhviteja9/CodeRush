'use client';

import { useEffect, useRef, useState, useCallback, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000/ws';

interface Problem {
  problem_id: string;
  title: string;
  description: string;
  examples: { input: string; output: string }[];
  template: string;
}

interface Opponent {
  name: string;
}

type GameState = 'connecting' | 'queued' | 'matched' | 'playing' | 'submitted' | 'ended';
type OpponentState = 'idle' | 'typing' | 'running' | 'submitted';

function DuelContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const language = searchParams.get('lang') || 'python';
  const guestId = searchParams.get('guest');

  const wsRef = useRef<WebSocket | null>(null);
  const [gameState, setGameState] = useState<GameState>('connecting');
  const [matchId, setMatchId] = useState<string | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [opponent, setOpponent] = useState<Opponent | null>(null);
  const [code, setCode] = useState<string>('');
  const [submitResult, setSubmitResult] = useState<string | null>(null);
  const [winner, setWinner] = useState<{ id: string; name: string; isYou: boolean } | null>(null);
  const [queueTime, setQueueTime] = useState<number>(0);
  const [matchTime, setMatchTime] = useState<number>(0);
  const [needSignup, setNeedSignup] = useState(false);
  const [opponentState, setOpponentState] = useState<OpponentState>('idle');
  const [opponentTests, setOpponentTests] = useState<{ passed: number; total: number } | null>(null);

  // Queue timer
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (gameState === 'queued') {
      interval = setInterval(() => {
        setQueueTime((t) => t + 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [gameState]);

  // Match timer
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (gameState === 'playing') {
      interval = setInterval(() => {
        setMatchTime((t) => t + 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [gameState]);

  // WebSocket connection
  useEffect(() => {
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('WebSocket connected');
      // Send HELLO message
      ws.send(JSON.stringify({
        type: 'HELLO',
        lang: language,
        guest_id: guestId,
      }));
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleMessage(data);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    ws.onclose = () => {
      console.log('WebSocket closed');
    };

    return () => {
      ws.close();
    };
  }, [language, guestId]);

  const handleMessage = useCallback((data: any) => {
    console.log('Received:', data);

    switch (data.type) {
      case 'QUEUE_JOINED':
        setGameState('queued');
        break;

      case 'MATCH_FOUND':
        setGameState('playing');
        setMatchId(data.match_id);
        setProblem(data.problem);
        setOpponent(data.opponent);
        setCode(data.problem.template);
        setQueueTime(0);
        setOpponentState('idle');
        setOpponentTests(null);
        break;

      case 'SUBMIT_RESULT':
        setSubmitResult(data.result);
        if (data.result === 'ACCEPTED') {
          setGameState('submitted');
        }
        break;

      case 'MATCH_END':
        setGameState('ended');
        setWinner({
          id: data.winner_id,
          name: data.is_you ? 'You' : 'Player 2',
          isYou: data.is_you,
        });
        break;

      case 'OPPONENT_STATUS':
        setOpponentState(data.opponent_state);
        break;

      case 'OPPONENT_TESTS':
        setOpponentTests({ passed: data.tests_passed, total: data.total_tests });
        break;

      case 'NEED_SIGNUP':
        setNeedSignup(true);
        break;

      case 'ERROR':
        console.error('Server error:', data.message);
        break;
    }
  }, []);

  const handleSubmit = () => {
    if (wsRef.current && matchId && code.trim()) {
      wsRef.current.send(JSON.stringify({
        type: 'SUBMIT',
        match_id: matchId,
        code: code,
      }));
      setSubmitResult(null);
    }
  };

  const handlePlayAgain = () => {
    router.push('/');
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  // Need Signup Wall
  if (needSignup) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center p-8">
        <div className="text-center max-w-md">
          <div className="text-6xl mb-6">🔒</div>
          <h1 className="text-3xl font-bold mb-4">Free Matches Used!</h1>
          <p className="text-gray-400 mb-8">
            You've used all your free guest matches. Sign up to continue playing unlimited duels!
          </p>
          <div className="space-y-4">
            <button
              onClick={() => router.push('/signup')}
              className="w-full py-3 px-6 rounded-xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500"
            >
              Sign Up for Free
            </button>
            <button
              onClick={() => router.push('/')}
              className="w-full py-3 px-6 rounded-xl font-bold bg-slate-700 hover:bg-slate-600"
            >
              Back to Home
            </button>
          </div>
        </div>
      </main>
    );
  }

  // Match Ended - Show Result
  if (gameState === 'ended' && winner) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center p-8">
        <div className="text-center max-w-md">
          <div className={`text-8xl mb-6 ${winner.isYou ? 'animate-bounce' : ''}`}>
            {winner.isYou ? '🏆' : '😔'}
          </div>
          <h1 className={`text-4xl font-bold mb-4 ${winner.isYou ? 'text-green-400' : 'text-red-400'}`}>
            {winner.isYou ? 'You Win!' : 'Player 2 Wins'}
          </h1>
          <p className="text-gray-400 mb-2">
            {winner.isYou 
              ? 'Congratulations! You solved it first!' 
              : 'Player 2 solved it first.'}
          </p>
          <p className="text-sm text-gray-500 mb-8">
            Match time: {formatTime(matchTime)}
          </p>
          <button
            onClick={handlePlayAgain}
            className="py-3 px-8 rounded-xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500"
          >
            Play Again
          </button>
        </div>
      </main>
    );
  }

  // Connecting / Queued State
  if (gameState === 'connecting' || gameState === 'queued') {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center p-8">
        <div className="text-center">
          <div className="text-6xl mb-6 animate-pulse">⚔️</div>
          <h1 className="text-2xl font-bold mb-4">
            {gameState === 'connecting' ? 'Connecting...' : 'Finding Opponent...'}
          </h1>
          {gameState === 'queued' && (
            <>
              <p className="text-gray-400 mb-4">
                Waiting time: {formatTime(queueTime)}
              </p>
              <div className="flex items-center justify-center gap-2">
                <div className="w-2 h-2 bg-purple-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <div className="w-2 h-2 bg-purple-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <div className="w-2 h-2 bg-purple-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </>
          )}
        </div>
      </main>
    );
  }

  // Playing State - Main Duel UI
  return (
    <main className="min-h-screen p-4 md:p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-4">
          <span className="text-2xl">⚔️</span>
          <div>
            <h1 className="font-bold text-lg">Coding Duel</h1>
            <p className="text-sm text-gray-400">
              vs {opponent?.name || 'Player 2'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          {/* Opponent Status */}
          <div className={`px-4 py-2 rounded-lg text-sm ${
            opponentState === 'submitted' 
              ? 'bg-green-500/20 text-green-400' 
              : opponentState === 'running'
              ? 'bg-yellow-500/20 text-yellow-400'
              : opponentState === 'typing'
              ? 'bg-blue-500/20 text-blue-400'
              : 'bg-slate-800 text-gray-400'
          }`}>
            {opponentState === 'typing' && (
              <span className="flex items-center gap-2">
                <span className="animate-pulse">✏️</span> Player 2 is typing...
              </span>
            )}
            {opponentState === 'running' && (
              <span className="flex items-center gap-2">
                <span className="animate-spin">⚙️</span> Player 2 is running tests...
                {opponentTests && <span>({opponentTests.passed}/{opponentTests.total})</span>}
              </span>
            )}
            {opponentState === 'submitted' && (
              <span className="flex items-center gap-2">
                ✓ Player 2 submitted!
              </span>
            )}
            {opponentState === 'idle' && (
              <span>Player 2</span>
            )}
          </div>
          <div className="px-4 py-2 bg-slate-800 rounded-lg">
            <span className="text-sm text-gray-400">Time: </span>
            <span className="font-mono font-bold">{formatTime(matchTime)}</span>
          </div>
          <div className={`px-3 py-1 rounded-full text-sm ${
            language === 'python' ? 'bg-purple-500/20 text-purple-300' : 'bg-orange-500/20 text-orange-300'
          }`}>
            {language === 'python' ? '🐍 Python' : '☕ Java'}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 h-[calc(100vh-160px)]">
        {/* Problem Panel */}
        <div className="bg-slate-800/50 rounded-xl p-6 overflow-auto border border-slate-700">
          <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
            <span className="text-yellow-400">📝</span>
            {problem?.title}
          </h2>
          <p className="text-gray-300 mb-6">{problem?.description}</p>
          
          <div className="mb-4">
            <h3 className="font-semibold text-gray-400 mb-2">Examples:</h3>
            <div className="space-y-3">
              {problem?.examples.map((ex, i) => (
                <div key={i} className="bg-slate-900/50 rounded-lg p-3">
                  <div className="text-sm">
                    <span className="text-gray-500">Input: </span>
                    <code className="text-green-400">{ex.input}</code>
                  </div>
                  <div className="text-sm">
                    <span className="text-gray-500">Output: </span>
                    <code className="text-blue-400">{ex.output}</code>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Code Editor Panel */}
        <div className="flex flex-col bg-slate-800/50 rounded-xl border border-slate-700 overflow-hidden">
          <div className="flex items-center justify-between px-4 py-2 bg-slate-900/50 border-b border-slate-700">
            <span className="text-sm text-gray-400">Code Editor</span>
            {submitResult && (
              <span className={`px-2 py-1 rounded text-xs font-bold ${
                submitResult === 'ACCEPTED' 
                  ? 'bg-green-500/20 text-green-400' 
                  : 'bg-red-500/20 text-red-400'
              }`}>
                {submitResult}
              </span>
            )}
          </div>
          
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            className="flex-1 p-4 bg-slate-900 text-gray-100 font-mono text-sm resize-none focus:outline-none code-editor"
            placeholder="Write your code here..."
            spellCheck={false}
          />
          
          <div className="p-4 bg-slate-900/50 border-t border-slate-700">
            <button
              onClick={handleSubmit}
              disabled={gameState === 'submitted' || !code.trim()}
              className="w-full py-3 px-6 rounded-xl font-bold text-lg transition-all duration-200 
                         bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-500 hover:to-emerald-500
                         disabled:opacity-50 disabled:cursor-not-allowed
                         shadow-lg hover:shadow-green-500/25"
            >
              {gameState === 'submitted' ? '✓ Submitted' : '🚀 Submit Solution'}
            </button>
          </div>
        </div>
      </div>
    </main>
  );
}

export default function DuelPage() {
  return (
    <Suspense fallback={
      <main className="flex min-h-screen flex-col items-center justify-center p-8">
        <div className="text-center">
          <div className="text-6xl mb-6 animate-pulse">⚔️</div>
          <h1 className="text-2xl font-bold mb-4">Loading...</h1>
        </div>
      </main>
    }>
      <DuelContent />
    </Suspense>
  );
}
