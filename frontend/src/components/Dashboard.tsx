import React, { useState } from 'react';
import TradeTicket from './TradeTicket';
import MarketScanner from './MarketScanner';
import TradeLedger from './TradeLedger';
import { Search, Loader2, AlertCircle } from 'lucide-react';

const Dashboard: React.FC = () => {
  const [ticker, setTicker] = useState('');
  const [isCentaur, setIsCentaur] = useState(false);
  const [loading, setLoading] = useState(false);
  const [analysisData, setAnalysisData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [ledgerRefreshKey, setLedgerRefreshKey] = useState(0);

  const handleSearch = async (e?: React.FormEvent, tickerToSearch?: string) => {
    if (e) e.preventDefault();
    const symbol = (tickerToSearch || ticker).toUpperCase();
    if (!symbol) return;

    setLoading(true);
    setError(null);
    setAnalysisData(null);
    
    try {
      const response = await fetch(`http://localhost:5002/analyze?ticker=${symbol}&centaur=${isCentaur}`);
      const data = await response.json();
      
      if (data.error || data.message) {
        setError(data.error || data.message);
      } else {
        setAnalysisData(data);
        setTicker(symbol);
      }
    } catch (err) {
      setError('Failed to connect to discovery engine. Is the backend running?');
      console.error('Error fetching analysis:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectTicker = (selectedTicker: string) => {
    handleSearch(undefined, selectedTicker);
  };

  const handleTradeLogged = () => {
    setLedgerRefreshKey(prev => prev + 1);
  };

  return (
    <div className="min-h-screen bg-[#0a0f18] text-gray-100 font-sans flex flex-col">
      {/* Top Navigation / Branding */}
      <nav className="border-b border-gray-800 bg-[#0d1421] px-8 py-4 flex justify-between items-center sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="bg-blue-600 p-2 rounded-lg">
            <Search className="text-white" size={20} />
          </div>
          <div>
            <h1 className="text-xl font-black tracking-tighter text-white uppercase">Options IQ <span className="text-blue-500">Gemini</span></h1>
            <div className="text-[10px] text-gray-500 font-bold uppercase tracking-widest">Precision Discovery Engine</div>
          </div>
        </div>
        
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 px-3 py-1 bg-green-500/10 border border-green-500/20 rounded-full">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
            <span className="text-[10px] font-bold text-green-500 uppercase">System Live</span>
          </div>
        </div>
      </nav>

      <div className="flex flex-1">
        {/* Sidebar Scanner */}
        <MarketScanner onSelectTicker={handleSelectTicker} />

        {/* Main Content Area */}
        <main className="flex-1 p-8 overflow-y-auto space-y-8">
          {/* Search Bar Section */}
          <section className="bg-[#0d1421] p-1 rounded-2xl border border-gray-800 shadow-2xl">
            <form onSubmit={(e) => handleSearch(e)} className="flex items-center">
              <div className="pl-6 text-gray-500">
                <Search size={20} />
              </div>
              <input
                type="text"
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                placeholder="ENTER TICKER SYMBOL (E.G. NVDA, TSLA)..."
                className="flex-1 bg-transparent border-none focus:ring-0 text-lg font-bold py-6 px-4 placeholder:text-gray-700 uppercase"
              />
              <div className="flex items-center gap-2 mr-4 px-4 py-2 bg-gray-900/50 rounded-xl border border-gray-800">
                <span className={`text-[10px] font-black uppercase tracking-tighter ${isCentaur ? 'text-purple-500' : 'text-gray-600'}`}>
                  Centaur Mode
                </span>
                <button
                  type="button"
                  onClick={() => setIsCentaur(!isCentaur)}
                  className={`relative inline-flex h-5 w-10 items-center rounded-full transition-colors focus:outline-none ${
                    isCentaur ? 'bg-purple-600' : 'bg-gray-700'
                  }`}
                >
                  <span
                    className={`inline-block h-3 w-3 transform rounded-full bg-white transition-transform ${
                      isCentaur ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="m-2 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-800 text-white font-black px-8 py-4 rounded-xl transition-all flex items-center gap-2 uppercase tracking-widest text-sm shadow-lg shadow-blue-900/20"
              >
                {loading ? (
                  <>
                    <Loader2 className="animate-spin" size={18} />
                    Analyzing
                  </>
                ) : (
                  'Discover'
                )}
              </button>
            </form>
          </section>

          {/* Error State */}
          {error && (
            <div className="bg-red-500/10 border border-red-500/20 p-4 rounded-xl flex items-center gap-3 text-red-400">
              <AlertCircle size={20} />
              <span className="font-medium">{error}</span>
            </div>
          )}

          {/* Results Section */}
          {!analysisData && !loading && !error && (
            <div className="h-[400px] flex flex-col items-center justify-center text-gray-600 border-2 border-dashed border-gray-800 rounded-3xl">
              <Search size={48} className="mb-4 opacity-20" />
              <p className="font-bold uppercase tracking-widest text-sm">Awaiting Input Parameters</p>
              <p className="text-xs mt-2">Enter a ticker or use the Market Scanner sidebar</p>
            </div>
          )}

          {analysisData && (
            <div className="animate-in fade-in slide-in-from-bottom-4 duration-700">
              <TradeTicket data={analysisData} onTradeLogged={handleTradeLogged} />
            </div>
          )}

          {/* Trade Ledger Section */}
          <div className="animate-in fade-in slide-in-from-bottom-4 duration-700 delay-150">
            <TradeLedger key={ledgerRefreshKey} />
          </div>
          
          <footer className="mt-20 border-t border-gray-800 py-8 text-center">
            <p className="text-[10px] text-gray-600 font-bold uppercase tracking-widest">
              © 2026 Options IQ Gemini • First-Principles Discovery Engine
            </p>
          </footer>
        </main>
      </div>
    </div>
  );
};

export default Dashboard;
