import React from 'react';

interface PLTableProps {
  strike: number;
  premium: number;
  type: 'call' | 'put';
  currentPrice: number;
}

const ProfitLossTable: React.FC<PLTableProps> = ({ strike, premium, type, currentPrice }) => {
  const pricePoints = [-10, -5, -2, 0, 2, 5, 10]; // Percentage changes

  return (
    <div className="bg-gray-900/50 rounded-lg overflow-hidden border border-gray-700">
      <table className="w-full text-left text-xs">
        <thead className="bg-gray-800 text-gray-400 uppercase tracking-widest font-bold">
          <tr>
            <th className="px-4 py-2 text-[10px]">Price Move</th>
            <th className="px-4 py-2 text-[10px]">Target Price</th>
            <th className="px-4 py-2 text-[10px]">P/L ($)</th>
            <th className="px-4 py-2 text-[10px]">Return (%)</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-800">
          {pricePoints.map((pct) => {
            const targetPrice = currentPrice * (1 + pct / 100);
            let profit = 0;
            if (type === 'call') {
              profit = Math.max(0, targetPrice - strike) - premium;
            } else {
              profit = Math.max(0, strike - targetPrice) - premium;
            }
            const returnPct = (profit / premium) * 100;

            return (
              <tr key={pct} className="hover:bg-gray-800/50 transition-colors">
                <td className="px-4 py-2 font-mono">
                  <span className={pct > 0 ? 'text-green-500' : pct < 0 ? 'text-red-500' : 'text-gray-400'}>
                    {pct > 0 ? '+' : ''}{pct}%
                  </span>
                </td>
                <td className="px-4 py-2 text-gray-300 font-medium">${targetPrice.toFixed(2)}</td>
                <td className="px-4 py-2 font-bold">
                  <span className={profit > 0 ? 'text-green-400' : profit < 0 ? 'text-red-400' : 'text-gray-400'}>
                    ${profit.toFixed(2)}
                  </span>
                </td>
                <td className="px-4 py-2 font-bold">
                   <span className={returnPct > 0 ? 'text-green-400' : returnPct < 0 ? 'text-red-400' : 'text-gray-400'}>
                    {returnPct > 0 ? '+' : ''}{returnPct.toFixed(1)}%
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

export default ProfitLossTable;
