import React, { useState } from 'react';

interface TradeEducationTabProps {
  ticker: string;
  currentPrice: number;
  strike: number;
  premium: number;
  optionType: string;
}

export default function TradeEducationTab({ ticker, currentPrice, strike, premium, optionType }: TradeEducationTabProps) {
  const [activeTab, setActiveTab] = useState(0);
  const totalCost = premium * 100;
  const takeProfit = totalCost * 0.50;

  return (
    <div className="bg-[#161B22] border border-white/10 rounded-xl overflow-hidden text-[#E6EDF3] font-sans max-w-2xl">
      
      {/* HEADER */}
      <div className="p-4 border-b border-white/10 flex justify-between items-center">
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <span className="text-[#3B82F6]">🎓</span> Trade Education: {ticker}
          </h2>
          <p className="text-xs text-[#8B949E]">Understand the physics of this specific setup.</p>
        </div>
        <div className="bg-[#1C2128] border border-white/10 rounded-lg px-3 py-1 font-mono text-xs flex gap-2">
          <span className="font-semibold">{ticker}</span>
          <span>${currentPrice}</span>
          <span className="text-[#00C896] font-semibold uppercase">LONG {optionType}</span>
        </div>
      </div>

      {/* TABS */}
      <div className="flex gap-1 p-2 bg-[#0D1117]">
        {['1. Risk', '2. Zones', '3. Breakeven'].map((tab, idx) => (
          <button 
            key={idx}
            onClick={() => setActiveTab(idx)}
            className={`flex-1 py-2 text-xs font-semibold rounded-md transition-colors ${
              activeTab === idx ? 'bg-[#1C2128] text-white' : 'text-[#8B949E] hover:bg-white/5'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* PANEL 1: RISK / REWARD */}
      {activeTab === 0 && (
        <div className="p-5">
          <div className="flex justify-between items-end mb-4">
            <h3 className="font-semibold">Max Risk vs Expected Reward</h3>
            <span className="text-[10px] font-mono bg-[#00C896]/10 text-[#00C896] border border-[#00C896]/30 px-2 py-1 rounded">RISK DEFINED ✓</span>
          </div>

          <div className="flex gap-3 mb-6">
            <div className="flex-1 bg-[#1C2128] border border-white/10 rounded-lg p-3">
              <div className="font-mono text-xl font-bold text-[#FF4444]">-${totalCost.toFixed(2)}</div>
              <div className="text-[10px] text-[#8B949E] uppercase tracking-wider mt-1">Max Loss (If held to 0)</div>
            </div>
            <div className="flex-1 bg-[#1C2128] border border-white/10 rounded-lg p-3">
              <div className="font-mono text-xl font-bold text-[#00C896]">Infinite</div>
              <div className="text-[10px] text-[#8B949E] uppercase tracking-wider mt-1">Max Profit</div>
            </div>
            <div className="flex-1 bg-[#1C2128] border border-[#F59E0B]/30 rounded-lg p-3">
              <div className="font-mono text-xl font-bold text-[#F59E0B]">+${takeProfit.toFixed(2)}</div>
              <div className="text-[10px] text-[#8B949E] uppercase tracking-wider mt-1">Quant 50% Target</div>
            </div>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex gap-2 items-start bg-[#1C2128] border border-white/10 p-2.5 rounded-md">
              <span className="text-[#00C896] mt-0.5">💡</span>
              <p className="text-[#8B949E]"><strong>Capital Efficiency:</strong> You are controlling 100 shares of {ticker} ($2,003 value) for only ${totalCost}. Your maximum risk is strictly capped at the ${totalCost} you pay upfront.</p>
            </div>
          </div>
        </div>
      )}

      {/* PANEL 2: STRIKE ZONES */}
      {activeTab === 1 && (
        <div className="p-5">
           <div className="flex justify-between items-end mb-4">
            <h3 className="font-semibold">Strike Zone Visualization</h3>
            <span className="text-[10px] font-mono bg-[#FF4444]/10 text-[#FF4444] border border-[#FF4444]/30 px-2 py-1 rounded">CURRENTLY OTM ✗</span>
          </div>
          
          {/* Visual Number Line Concept */}
          <div className="relative h-24 bg-[#1C2128] rounded-lg border border-white/10 mt-6 flex items-center px-4">
            <div className="absolute left-0 right-0 h-1 bg-white/10"></div>
            
            {/* Current Price Marker */}
            <div className="absolute left-[20%] flex flex-col items-center -mt-10">
              <div className="w-3 h-3 rounded-full bg-[#3B82F6] border-2 border-[#161B22] z-10"></div>
              <div className="w-0.5 h-10 bg-[#3B82F6]"></div>
              <span className="font-mono text-[10px] mt-1 text-[#3B82F6] font-bold">${currentPrice}</span>
              <span className="text-[8px] text-[#8B949E]">Current</span>
            </div>

            {/* Strike Marker */}
            <div className="absolute left-[50%] flex flex-col items-center -mt-10">
              <div className="w-3 h-3 rounded-full bg-[#F59E0B] border-2 border-[#161B22] z-10"></div>
              <div className="w-0.5 h-10 bg-[#F59E0B]"></div>
              <span className="font-mono text-[10px] mt-1 text-[#F59E0B] font-bold">${strike}</span>
              <span className="text-[8px] text-[#8B949E]">Strike Target</span>
            </div>

             {/* Breakeven Marker */}
             <div className="absolute left-[80%] flex flex-col items-center -mt-10">
              <div className="w-3 h-3 rounded-full bg-[#00C896] border-2 border-[#161B22] z-10"></div>
              <div className="w-0.5 h-10 bg-[#00C896]"></div>
              <span className="font-mono text-[10px] mt-1 text-[#00C896] font-bold">${(strike + premium).toFixed(2)}</span>
              <span className="text-[8px] text-[#8B949E]">Breakeven</span>
            </div>
          </div>
          
          <p className="text-xs text-[#8B949E] mt-4 italic">For a Long Call, the stock must cross above the orange Strike Target to gain intrinsic value, and cross the green Breakeven to profit at expiration.</p>
        </div>
      )}

      {/* PANEL 3: BREAKEVEN */}
      {activeTab === 2 && (
        <div className="p-5">
          <div className="flex justify-between items-end mb-4">
            <h3 className="font-semibold">Breakeven Math</h3>
            <span className="text-[10px] font-mono bg-[#F59E0B]/10 text-[#F59E0B] border border-[#F59E0B]/30 px-2 py-1 rounded">
              BE = ${(optionType.toUpperCase() === 'CALL' ? strike + premium : strike - premium).toFixed(2)}
            </span>
          </div>

          <div className="bg-[#1C2128] border border-white/10 rounded-lg p-4 font-mono text-sm space-y-2">
            <div className="flex justify-between">
              <span className="text-[#8B949E]">Strike Price</span>
              <span className="font-semibold">${strike.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#8B949E]">Premium Paid</span>
              <span className="text-[#FF4444]">+${premium.toFixed(2)}</span>
            </div>
            <hr className="border-white/10 my-2" />
            <div className="flex justify-between text-base">
              <span className="text-[#8B949E]">Breakeven Price</span>
              <span className="text-[#F59E0B] font-bold">
                ${(optionType.toUpperCase() === 'CALL' ? strike + premium : strike - premium).toFixed(2)}
              </span>
            </div>
          </div>

          <div className="flex gap-2 items-start bg-[#1C2128] border border-[#F59E0B]/20 p-3 rounded-md mt-6">
            <span className="text-[#F59E0B] mt-0.5">⚠</span>
            <p className="text-xs text-[#8B949E] leading-relaxed">
              <strong className="text-[#E6EDF3]">The Volatility Tax:</strong> The stock must reach the breakeven price at expiration just for you to make $0.00. This is exactly why we execute our <strong className="text-[#00C896]">50% Take-Profit Target</strong> early, utilizing Delta to outrun Time Decay (Theta), rather than holding the contract to expiration.
            </p>
          </div>
        </div>
      )}
    </div>
  );
} 