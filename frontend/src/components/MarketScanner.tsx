import React, { useState } from 'react';
import { Radar, Zap, Loader2, ChevronRight, List, Globe } from 'lucide-react';
import UniversalScanner from './UniversalScanner';

interface MarketScannerProps {
  onSelectTicker: (ticker: string) => void;
}

const MarketScanner: React.FC<MarketScannerProps> = ({ onSelectTicker }) => {
  const [activeTab, setActiveTab] = useState<'watch' | 'universal'>('watch');
  const [scanning, setScanning] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const [watchlist, setWatchlist] = useState('SPY, QQQ, IWM, TLT, AAPL, MSFT, AMZN, NVDA, TSLA, AMD');

  const runScan = async () => {
    setScanning(true);
    try {
      const response = await fetch(`http://localhost:5002/scan?tickers=${encodeURIComponent(watchlist)}`);
      const data = await response.json();
      setResults(data);
    } catch (err) {
      console.error('Scan failed:', err);
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="w-80 border-r border-gray-800 bg-[#0d1421] h-[calc(100vh-73px)] flex flex-col sticky top-[73px]">
      {/* Tab Switcher */}
      <div className="flex border-b border-gray-800">
        <button
          onClick={() => setActiveTab('watch')}
          className={`flex-1 py-3 text-[10px] font-black uppercase tracking-widest flex items-center justify-center gap-2 transition-all ${
            activeTab === 'watch' ? 'bg-blue-600/10 text-blue-500 border-b-2 border-blue-600' : 'text-gray-600 hover:text-gray-400'
          }`}
        >
          <List size={14} />
          Watchlist
        </button>
        <button
          onClick={() => setActiveTab('universal')}
          className={`flex-1 py-3 text-[10px] font-black uppercase tracking-widest flex items-center justify-center gap-2 transition-all ${
            activeTab === 'universal' ? 'bg-purple-600/10 text-purple-500 border-b-2 border-purple-600' : 'text-gray-600 hover:text-gray-400'
          }`}
        >
          <Globe size={14} />
          Universal
        </button>
      </div>

      <div className="flex-1 overflow-y-auto">
        {activeTab === 'watch' ? (
          <div className="flex flex-col h-full">
            <div className="p-6 border-b border-gray-800 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-black uppercase tracking-widest text-gray-400 flex items-center gap-2">
                  <Radar size={16} className="text-blue-500" />
                  Market Scanner
                </h2>
                <button
                  onClick={runScan}
                  disabled={scanning}
                  className="p-2 bg-blue-600/10 hover:bg-blue-600/20 text-blue-500 rounded-lg transition-colors disabled:opacity-50"
                >
                  {scanning ? <Loader2 size={16} className="animate-spin" /> : <Zap size={16} />}
                </button>
              </div>
              
              <div className="space-y-2">
                <label className="text-[10px] text-gray-500 font-bold uppercase tracking-widest flex items-center gap-2">
                  <List size={12} />
                  Scan Watchlist
                </label>
                <textarea
                  value={watchlist}
                  onChange={(e) => setWatchlist(e.target.value.toUpperCase())}
                  placeholder="AAPL, TSLA, NVDA..."
                  rows={2}
                  className="w-full bg-gray-900/50 border border-gray-800 rounded-lg p-2 text-xs font-mono text-gray-300 focus:outline-none focus:ring-1 focus:ring-blue-500/50 resize-none"
                />
              </div>
            </div>

            <div className="flex-1 p-4 space-y-3">
              {scanning && (
                <div className="flex flex-col items-center justify-center h-32 text-gray-600">
                  <Loader2 className="animate-spin mb-2" size={24} />
                  <span className="text-[10px] font-bold uppercase tracking-widest">Scanning Markets...</span>
                </div>
              )}

              {!scanning && results.length === 0 && (
                <div className="text-center py-12 text-gray-700">
                  <Radar size={32} className="mx-auto mb-2 opacity-20" />
                  <span className="text-[10px] font-bold uppercase tracking-widest">No Active Results</span>
                </div>
              )}

              {results.map((setup) => (
                <button
                  key={setup.ticker}
                  onClick={() => onSelectTicker(setup.ticker)}
                  className="w-full text-left bg-gray-800/40 hover:bg-gray-800/80 border border-gray-800 rounded-xl p-4 transition-all group"
                >
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <div className="text-lg font-black text-white flex items-center gap-2 uppercase">
                        {setup.ticker}
                        {setup.is_compressed && <Zap size={14} className="text-purple-500 animate-pulse" />}
                      </div>
                      <div className="text-[10px] text-blue-500 font-bold uppercase tracking-widest">${setup.last_price}</div>
                    </div>
                    <ChevronRight size={16} className="text-gray-600 group-hover:text-blue-500 transition-colors" />
                  </div>
                  
                  <div className="flex gap-4">
                    <div className="flex flex-col">
                      <span className="text-[8px] text-gray-600 font-black uppercase">IVR</span>
                      <span className={`text-xs font-bold ${setup.iv_rank > 70 ? 'text-red-500' : 'text-green-500'}`}>{setup.iv_rank}%</span>
                    </div>
                    <div className="flex flex-col">
                      <span className="text-[8px] text-gray-600 font-black uppercase">Trend</span>
                      <span className={`text-xs font-bold ${setup.trend === 'UPTREND' ? 'text-green-500' : 'text-red-500'}`}>{setup.trend === 'UPTREND' ? 'UP' : 'DN'}</span>
                    </div>
                    <div className="flex flex-col">
                      <span className="text-[8px] text-gray-600 font-black uppercase">RSI</span>
                      <span className="text-xs font-bold text-white">{setup.rsi}</span>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="p-6">
            <UniversalScanner onSelectTicker={onSelectTicker} />
          </div>
        )}
      </div>
      
      <div className="p-4 border-t border-gray-800 bg-gray-900/30">
         <div className="text-[9px] text-gray-600 font-bold uppercase tracking-widest">
           {activeTab === 'watch' ? 'Logic: Trend + Squeeze Detection' : 'Universe: S&P 500 Index Filter'}
         </div>
      </div>
    </div>
  );
};

export default MarketScanner;
