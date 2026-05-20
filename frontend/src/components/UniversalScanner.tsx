import React, { useState } from 'react';
import { Globe, Zap, Loader2, ChevronRight, AlertTriangle } from 'lucide-react';

interface UniversalScannerProps {
  onSelectTicker: (ticker: string) => void;
}

const UniversalScanner: React.FC<UniversalScannerProps> = ({ onSelectTicker }) => {
  const [scanning, setScanning] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const [telemetry, setTelemetry] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string>('');
  
  // Sieve Toggles
  const [direction, setDirection] = useState<'bullish' | 'bearish' | 'both'>('bullish');
  const [sieveVolm, setSieveVolm] = useState(true);
  const [sieveFractal, setSieveFractal] = useState(true);
  const [sieveVol, setSieveVol] = useState(true);

  const runUniversalScan = async () => {
    setScanning(true);
    setError(null);
    setResults([]);
    setTelemetry(null);
    setStatus('Querying S&P 500 Index...');
    
    try {
      const queryParams = new URLSearchParams({
        direction,
        sieve_volm: String(sieveVolm),
        sieve_fractal: String(sieveFractal),
        sieve_vol: String(sieveVol)
      });

      const response = await fetch(`http://localhost:5002/scan/universal?${queryParams}`);
      const data = await response.json();
      
      if (!response.ok) {
        throw new Error(data.error || `Server Error: ${response.status}`);
      }

      setResults(data.results);
      setTelemetry(data.telemetry);
      
      if (data.results.length === 0) {
        setStatus('Scan Complete: No setups met the Fantastic 4-Sieve criteria.');
      } else {
        setStatus(`Scan Complete: Found ${data.results.length} high-conviction leads.`);
      }
    } catch (err: any) {
      console.error('Universal Scan failed:', err);
      setError(err.message || 'Connection failed. Is the backend running?');
      setStatus('');
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex flex-col">
          <h2 className="text-sm font-black uppercase tracking-widest text-purple-400 flex items-center gap-2">
            <Globe size={16} />
            Universal Quant Sieve
          </h2>
          <span className="text-[8px] text-gray-600 font-bold uppercase tracking-tighter">S&P 500 Institutional Filters</span>
        </div>
        <button
          onClick={runUniversalScan}
          disabled={scanning}
          className="p-2 bg-purple-600/10 hover:bg-purple-600/20 text-purple-500 rounded-lg transition-colors disabled:opacity-50"
        >
          {scanning ? <Loader2 size={16} className="animate-spin" /> : <Zap size={16} />}
        </button>
      </div>

      {/* Telemetry Breakdown */}
      {telemetry && (
        <div className="bg-purple-900/5 border border-purple-500/10 rounded-xl p-3 space-y-2">
          <div className="flex justify-between items-center pb-1 border-b border-purple-500/10">
            <span className="text-[8px] text-purple-400 font-black uppercase tracking-widest">Sieve Telemetry</span>
            <span className="text-[10px] text-white font-bold">{telemetry.total_candidates} Analyzed</span>
          </div>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1">
            <div className="flex justify-between text-[8px] font-bold">
              <span className="text-gray-600 uppercase">High IV Rank</span>
              <span className="text-red-500/70">{telemetry.failed_iv_rank}</span>
            </div>
            <div className="flex justify-between text-[8px] font-bold">
              <span className="text-gray-600 uppercase">Vol Mismatch</span>
              <span className="text-red-500/70">{telemetry.failed_volm_mismatch}</span>
            </div>
            <div className="flex justify-between text-[8px] font-bold">
              <span className="text-gray-600 uppercase">No Squeeze</span>
              <span className="text-red-500/70">{telemetry.failed_squeeze}</span>
            </div>
            <div className="flex justify-between text-[8px] font-bold">
              <span className="text-gray-600 uppercase">Low Liquidity</span>
              <span className="text-red-500/70">{telemetry.failed_liquidity}</span>
            </div>
          </div>
          <div className="pt-1 flex justify-between items-center border-t border-purple-500/10">
            <span className="text-[8px] text-gray-400 font-black uppercase">Final Passed</span>
            <span className="text-[10px] text-green-500 font-black">{telemetry.passed}</span>
          </div>
        </div>
      )}

      {/* Configuration Section */}
      <div className="bg-gray-900/40 border border-gray-800 rounded-xl p-4 space-y-4">
        <div className="space-y-1">
          <label className="text-[8px] text-gray-500 font-black uppercase tracking-widest">Market Direction</label>
          <select 
            value={direction}
            onChange={(e) => setDirection(e.target.value as any)}
            className="w-full bg-gray-950 border border-gray-800 rounded-lg p-2 text-[10px] font-bold text-white uppercase focus:outline-none focus:ring-1 focus:ring-purple-500/50"
          >
            <option value="bullish">Bullish Bias (Long Calls)</option>
            <option value="bearish">Bearish Bias (Long Puts)</option>
            <option value="both">Market Neutral / All Trends</option>
          </select>
        </div>

        <div className="space-y-3">
          <label className="text-[8px] text-gray-500 font-black uppercase tracking-widest">Active Sieves</label>
          
          <div className="flex items-center justify-between group">
            <span className="text-[10px] text-gray-400 font-medium">HV &gt; IV Mismatch</span>
            <button 
              onClick={() => setSieveVolm(!sieveVolm)}
              className={`w-8 h-4 rounded-full transition-colors relative ${sieveVolm ? 'bg-purple-600' : 'bg-gray-800'}`}
            >
              <div className={`absolute top-1 w-2 h-2 bg-white rounded-full transition-all ${sieveVolm ? 'left-5' : 'left-1'}`} />
            </button>
          </div>

          <div className="flex items-center justify-between group">
            <span className="text-[10px] text-gray-400 font-medium">Fractal Squeeze (Daily+Weekly)</span>
            <button 
              onClick={() => setSieveFractal(!sieveFractal)}
              className={`w-8 h-4 rounded-full transition-colors relative ${sieveFractal ? 'bg-purple-600' : 'bg-gray-800'}`}
            >
              <div className={`absolute top-1 w-2 h-2 bg-white rounded-full transition-all ${sieveFractal ? 'left-5' : 'left-1'}`} />
            </button>
          </div>

          <div className="flex items-center justify-between group">
            <span className="text-[10px] text-gray-400 font-medium">Volume Surge (1.5x RVOL)</span>
            <button 
              onClick={() => setSieveVol(!sieveVol)}
              className={`w-8 h-4 rounded-full transition-colors relative ${sieveVol ? 'bg-purple-600' : 'bg-gray-800'}`}
            >
              <div className={`absolute top-1 w-2 h-2 bg-white rounded-full transition-all ${sieveVol ? 'left-5' : 'left-1'}`} />
            </button>
          </div>
        </div>
      </div>

      {status && !error && (
        <div className="text-[9px] text-gray-400 font-bold uppercase tracking-widest animate-pulse px-2">
          {status}
        </div>
      )}

      {error && (
        <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-xl flex items-start gap-3 text-red-400">
          <AlertTriangle size={16} className="shrink-0 mt-0.5" />
          <div className="flex flex-col gap-1">
            <span className="text-[10px] font-black uppercase tracking-widest">Scanner Alert</span>
            <span className="text-[10px] leading-tight font-medium">{error}</span>
          </div>
        </div>
      )}

      <div className="space-y-2">
        {scanning && (
          <div className="py-12 flex flex-col items-center justify-center text-gray-600 border border-dashed border-gray-800 rounded-2xl">
            <Loader2 className="animate-spin mb-3 text-purple-500" size={24} />
            <span className="text-[10px] font-black uppercase tracking-widest text-gray-500">Processing Sieves...</span>
            <span className="text-[8px] mt-1 text-gray-700 italic">May take up to 30s for deep fractal analysis</span>
          </div>
        )}

        {!scanning && results.length === 0 && !error && (
          <div className="text-center py-6 border border-dashed border-gray-800 rounded-xl">
            <span className="text-[9px] font-bold text-gray-700 uppercase">No active Squeeze leads</span>
          </div>
        )}

        {results.map((setup) => (
          <button
            key={setup.ticker}
            onClick={() => onSelectTicker(setup.ticker)}
            className="w-full text-left bg-purple-900/10 hover:bg-purple-900/20 border border-purple-500/20 rounded-xl p-3 transition-all group border-l-2 border-l-purple-500"
          >
            <div className="flex justify-between items-start mb-2">
              <div>
                <div className="text-sm font-black text-white flex items-center gap-2 uppercase">
                  {setup.ticker}
                  <Zap size={12} className="text-purple-500 animate-pulse" />
                </div>
                <div className="text-[10px] text-gray-500 font-medium truncate w-32">{setup.name}</div>
              </div>
              <div className="text-right">
                <div className="text-[10px] text-purple-400 font-black">${setup.price}</div>
                <div className="text-[8px] text-gray-600 font-bold uppercase">RVOL {setup.relative_volume}x</div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 mb-3">
              <div className="bg-gray-900/50 p-1.5 rounded border border-gray-800">
                <div className="text-[8px] text-gray-500 font-black uppercase">HV vs IV</div>
                <div className="text-[10px] font-bold text-green-400">{setup.hv}% / {setup.iv}%</div>
              </div>
              <div className="bg-gray-900/50 p-1.5 rounded border border-gray-800">
                <div className="text-[8px] text-gray-500 font-black uppercase">Trend</div>
                <div className="text-[10px] font-bold text-white uppercase">{setup.trend === 'UPTREND' ? 'Bullish' : 'Bearish'}</div>
              </div>
            </div>

            <div className="flex flex-wrap gap-1">
              {setup.signals.map((signal: string, idx: number) => (
                <span key={idx} className="text-[7px] bg-purple-500/10 text-purple-400 border border-purple-500/20 px-1.5 py-0.5 rounded-full font-black uppercase tracking-tighter">
                  {signal}
                </span>
              ))}
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};

export default UniversalScanner;
