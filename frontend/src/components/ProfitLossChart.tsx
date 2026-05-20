import React from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, AreaChart, Area } from 'recharts';

interface PLChartProps {
  strike: number;
  premium: number;
  type: 'call' | 'put';
  currentPrice: number;
}

const ProfitLossChart: React.FC<PLChartProps> = ({ strike, premium, type, currentPrice }) => {
  // Generate data points for the chart
  const range = strike * 0.4; // Show 40% range around strike
  const data = [];
  
  for (let i = -20; i <= 20; i++) {
    const stockPrice = currentPrice + (i * (range / 20));
    if (stockPrice <= 0) continue;

    let profit = 0;
    if (type === 'call') {
      profit = Math.max(0, stockPrice - strike) - premium;
    } else {
      profit = Math.max(0, strike - stockPrice) - premium;
    }

    data.push({
      stockPrice: Math.round(stockPrice * 100) / 100,
      profit: Math.round(profit * 100) / 100,
    });
  }

  return (
    <div className="h-64 w-full bg-gray-900/50 rounded-lg p-4 border border-gray-700">
      <h3 className="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">P/L at Expiration</h3>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="colorProfit" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
              <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
            </linearGradient>
            <linearGradient id="colorLoss" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3}/>
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" vertical={false} />
          <XAxis 
            dataKey="stockPrice" 
            stroke="#9ca3af" 
            fontSize={12}
            tickFormatter={(value) => `$${value}`}
          />
          <YAxis 
            stroke="#9ca3af" 
            fontSize={12}
            tickFormatter={(value) => `$${value}`}
          />
          <Tooltip 
            contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }}
            itemStyle={{ color: '#f3f4f6' }}
            formatter={(value: number) => [`$${value}`, 'Profit/Loss']}
            labelFormatter={(label) => `Stock Price: $${label}`}
          />
          <ReferenceLine y={0} stroke="#9ca3af" strokeWidth={2} />
          <ReferenceLine x={currentPrice} stroke="#3b82f6" strokeDasharray="3 3" label={{ position: 'top', value: 'Current', fill: '#3b82f6', fontSize: 10 }} />
          <Area 
            type="monotone" 
            dataKey="profit" 
            stroke="#10b981" 
            fillOpacity={1} 
            fill="url(#colorProfit)" 
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default ProfitLossChart;
