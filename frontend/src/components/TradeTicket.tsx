import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Copy, TrendingUp, TrendingDown, Activity, Info, Table as TableIcon, Zap, BookOpen, CheckCircle, GraduationCap } from 'lucide-react';
import ProfitLossChart from './ProfitLossChart';
import ProfitLossTable from './ProfitLossTable';
import TradeEducationTab from './TradeEducationTab';

interface TradeTicketProps {
// ... same as before
  data: {
    ticker: string;
    last_price: number;
    rsi: number;
    trend: string;
    outperforming: boolean;
    volume_breakout: boolean;
    is_compressed: boolean;
    iv_rank: number;
    earnings_date: string | null;
    quant_candidates: any[];
    intelligence_report: string;
    signals?: string[];
    is_centaur?: boolean;
  };
  onTradeLogged?: () => void;
}

const TradeTicket: React.FC<TradeTicketProps> = ({ data, onTradeLogged }) => {
  const [logging, setLogging] = useState(false);
  const [logged, setLogged] = useState(false);
  const [activeView, setActiveView] = useState<'reasoning' | 'education'>('reasoning');
  
  const quantCandidates = data.quant_candidates || [];
  const bestOption = quantCandidates.length > 0 ? quantCandidates[0] : null;
  const isHighIV = data.iv_rank > 70;
  const isCentaur = data.is_centaur || (data.signals && data.signals.some(s => s.includes('CENTAUR')));

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    alert('Symbol copied to clipboard');
  };

  const logPaperTrade = async () => {
    if (!bestOption) return;
    setLogging(true);
    const setupContext = `Trend: ${data.trend}, RS: ${data.outperforming ? 'Outperforming' : 'Underperforming'}, Volume: ${data.volume_breakout ? 'Breakout' : 'Normal'}, Squeeze: ${data.is_compressed ? 'Coiled' : 'Normal'}${isCentaur ? ', Centaur: IBKR Verified' : ''}`;
    
    try {
      const response = await fetch('http://localhost:5002/journal/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ticker: data.ticker,
          occ_symbol: bestOption.symbol,
          contract_details: `${bestOption.expiration} ${bestOption.strike} ${bestOption.type.toUpperCase()}`,
          entry_price: bestOption.ask,
          target_price: bestOption.ask * 1.5,
          stop_loss: bestOption.ask * 0.7,
          setup_context: setupContext
        })
      });
      
      if (response.ok) {
        setLogged(true);
        if (onTradeLogged) onTradeLogged();
      }
    } catch (err) {
      console.error('Failed to log trade:', err);
    } finally {
      setLogging(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Earnings & Centaur Warnings */}
      <div className="flex flex-col gap-2">
        {data.earnings_date && (
          <div className="bg-yellow-500/10 border border-yellow-500/20 p-3 rounded-lg flex items-center gap-3 text-yellow-500 text-xs font-bold uppercase tracking-widest">
            <Info size={16} />
            🗓️ Upcoming Earnings: {data.earnings_date}. High Risk of IV Crush after this date.
          </div>
        )}
        
        {isCentaur && (
          <div className="bg-purple-500/10 border border-purple-500/20 p-3 rounded-lg flex items-center gap-3 text-purple-400 text-xs font-bold uppercase tracking-widest animate-in fade-in zoom-in duration-500">
            <Zap size={16} />
            🛡️ Centaur Handoff Active: IV and Liquidity Depth verified via IBKR Institutional Feed.
          </div>
        )}
      </div>

      {/* Stats HUD */}
      <div className={`grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4 p-6 bg-gray-800 rounded-xl border-2 transition-all duration-500 ${
        isHighIV ? 'border-red-500 animate-pulse shadow-[0_0_15px_rgba(239,68,68,0.5)]' : 'border-gray-700'
      }`}>
        <div className="flex flex-col">
          <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1">Ticker</span>
          <div className="flex items-center gap-2">
            <span className="text-2xl font-black text-white">{data.ticker}</span>
            <span className="text-sm font-medium text-blue-400">${data.last_price}</span>
          </div>
        </div>

        <div className="flex flex-col border-l border-gray-700 pl-4">
          <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1">Trend</span>
          <span className={`text-xl font-black ${
            data.trend === 'UPTREND' ? 'text-green-500' : 'text-red-500'
          }`}>{data.trend}</span>
        </div>

        <div className="flex flex-col border-l border-gray-700 pl-4">
          <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1">Rel. Strength</span>
          <span className={`text-xl font-black ${
            data.outperforming ? 'text-green-500' : 'text-gray-400'
          }`}>{data.outperforming ? 'ALPHA' : 'WEAK'}</span>
        </div>

        <div className="flex flex-col border-l border-gray-700 pl-4">
          <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1">Volume</span>
          <span className={`text-xl font-black ${
            data.volume_breakout ? 'text-blue-500' : 'text-gray-400'
          }`}>{data.volume_breakout ? 'BREAKOUT' : 'NORMAL'}</span>
        </div>

        <div className="flex flex-col border-l border-gray-700 pl-4">
          <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1">Squeeze</span>
          <div className="flex items-center gap-2">
            <span className={`text-xl font-black ${
              data.is_compressed ? 'text-purple-500 animate-pulse' : 'text-gray-400'
            }`}>{data.is_compressed ? 'COILED' : 'NORMAL'}</span>
          </div>
        </div>

        <div className="flex flex-col border-l border-gray-700 pl-4">
          <span className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1">IV Rank</span>
          <div className="flex items-center gap-2">
            <span className={`text-xl font-black ${isHighIV ? 'text-red-500' : 'text-white'}`}>
              {data.iv_rank}%
            </span>
          </div>
        </div>
      </div>

      {/* Main Analysis Area */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Trade Details & Chart */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 overflow-hidden min-h-[500px] flex flex-col">
          <div className="p-4 bg-gray-700/50 border-b border-gray-700 flex justify-between items-center">
            <h3 className="font-bold text-gray-200 flex items-center gap-2 text-sm">
              <TrendingUp size={16} className="text-green-500" />
              #1 Quant Recommendation
            </h3>
            {bestOption && (
              <div className="flex gap-2">
                <button 
                  onClick={() => copyToClipboard(bestOption.symbol)}
                  className="text-[10px] bg-gray-600 hover:bg-gray-500 text-white px-2 py-1 rounded flex items-center gap-1 transition-colors uppercase font-bold"
                >
                  <Copy size={12} /> {bestOption.symbol}
                </button>
              </div>
            )}
          </div>
          
          {bestOption ? (
            <div className="p-6 space-y-6 flex-1">
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-gray-900/50 p-3 rounded-lg border border-gray-700">
                  <span className="text-[10px] text-gray-500 uppercase font-bold">Strike</span>
                  <div className="text-xl font-bold">${bestOption.strike} {bestOption.type.toUpperCase()}</div>
                </div>
                <div className="bg-gray-900/50 p-3 rounded-lg border border-gray-700">
                  <span className="text-[10px] text-gray-500 uppercase font-bold">Expiration</span>
                  <div className="text-xl font-bold">{bestOption.expiration}</div>
                </div>
                <div className="bg-gray-900/50 p-3 rounded-lg border border-gray-700">
                  <span className="text-[10px] text-gray-500 uppercase font-bold">Delta</span>
                  <div className="text-xl font-bold text-blue-400">{bestOption.delta}</div>
                </div>
                <div className="bg-gray-900/50 p-3 rounded-lg border border-gray-700">
                  <span className="text-[10px] text-gray-500 uppercase font-bold">Efficiency (Δ/θ)</span>
                  <div className="text-xl font-bold text-purple-400">{bestOption.efficiency}</div>
                </div>
              </div>

              <ProfitLossChart 
                strike={bestOption.strike} 
                premium={bestOption.ask} 
                type={bestOption.type.toLowerCase() as 'call' | 'put'} 
                currentPrice={data.last_price} 
              />

              <div className="space-y-3">
                <h4 className="text-[10px] font-bold text-gray-500 uppercase tracking-widest flex items-center gap-2">
                  <TableIcon size={14} />
                  P/L Breakdown at Expiration
                </h4>
                <ProfitLossTable 
                  strike={bestOption.strike} 
                  premium={bestOption.ask} 
                  type={bestOption.type.toLowerCase() as 'call' | 'put'} 
                  currentPrice={data.last_price} 
                />
              </div>
            </div>
          ) : (
            <div className="p-12 flex-1 flex flex-col items-center justify-center text-center space-y-4">
              <Activity className="text-gray-600 mb-2 opacity-20" size={48} />
              <p className="text-gray-400 font-bold uppercase tracking-widest text-sm">No High-Precision Candidates Found</p>
              <p className="text-xs text-gray-600 max-w-xs leading-relaxed">
                None of the current option contracts for {data.ticker} passed the institutional "Gate" filters (Liquidity, Delta, and Efficiency).
              </p>
            </div>
          )}
        </div>

        {/* Gemini Reasoning & Education Toggle */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 flex flex-col min-h-[500px]">
          <div className="p-4 bg-gray-700/50 border-b border-gray-700 flex justify-between items-center">
            <div className="flex gap-2 p-1 bg-gray-900/50 rounded-lg border border-gray-700">
              <button 
                onClick={() => setActiveView('reasoning')}
                className={`px-4 py-1.5 text-[10px] font-black uppercase tracking-widest rounded-md transition-all flex items-center gap-2 ${
                  activeView === 'reasoning' ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/40' : 'text-gray-500 hover:text-gray-300'
                }`}
              >
                <Zap size={12} />
                Intelligence
              </button>
              <button 
                onClick={() => setActiveView('education')}
                disabled={!bestOption}
                className={`px-4 py-1.5 text-[10px] font-black uppercase tracking-widest rounded-md transition-all flex items-center gap-2 ${
                  activeView === 'education' ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/40' : 
                  !bestOption ? 'text-gray-700 cursor-not-allowed' : 'text-gray-500 hover:text-gray-300'
                }`}
              >
                <GraduationCap size={12} />
                Education
              </button>
            </div>

            <button
              onClick={logPaperTrade}
              disabled={logging || logged || !bestOption}
              className={`text-[10px] font-black uppercase tracking-widest px-4 py-2 rounded-lg transition-all flex items-center gap-2 ${
                logged 
                  ? 'bg-green-500/20 text-green-500 border border-green-500/50' 
                  : !bestOption 
                  ? 'bg-gray-700 text-gray-500 border border-gray-600 cursor-not-allowed'
                  : 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-900/20'
              }`}
            >
              {logged ? <CheckCircle size={14} /> : <BookOpen size={14} />}
              {logging ? 'Logging...' : logged ? 'Trade Logged' : 'Log Paper Trade'}
            </button>
          </div>
          
          <div className="flex-1 overflow-hidden flex flex-col">
            {activeView === 'reasoning' ? (
              <div className="p-6 prose prose-invert max-w-none overflow-y-auto max-h-[750px] scrollbar-thin scrollbar-thumb-gray-600 scrollbar-track-transparent">
                <ReactMarkdown>{data.intelligence_report}</ReactMarkdown>
              </div>
            ) : (
              <div className="p-6 overflow-y-auto max-h-[750px] flex justify-center items-start scrollbar-thin scrollbar-thumb-gray-600 scrollbar-track-transparent bg-[#0D1117]/30">
                {bestOption && (
                  <TradeEducationTab 
                    ticker={data.ticker}
                    currentPrice={data.last_price}
                    strike={bestOption.strike}
                    premium={bestOption.ask}
                    optionType={bestOption.type.charAt(0).toUpperCase() + bestOption.type.slice(1).toLowerCase()}
                  />
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default TradeTicket;
