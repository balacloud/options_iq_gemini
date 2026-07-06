import React, { useState, useEffect } from 'react';
import { Book, CheckCircle, Clock, TrendingUp, TrendingDown, Activity, Edit2, Trash2, Check, X, ShieldAlert, Heart, Zap, Hourglass } from 'lucide-react';

interface Trade {
  id: number;
  timestamp: string;
  ticker: string;
  occ_symbol?: string;
  contract_details: string;
  entry_price: number;
  exit_price: number | null;
  target_price: number;
  stop_loss: number;
  setup_context: string;
  status: 'OPEN' | 'CLOSED';
  final_pl: number | null;
}

interface MonitorData {
  id: number;
  ticker: string;
  contract: string;
  current_price: number;
  unrealized_pl: number;
  delta: number;
  theta: number;
  efficiency: number;
  health_status: 'HEALTHY' | 'VULNERABLE' | 'GAMMA SURGE' | 'SELL TO CLOSE';
  kill_switch: boolean;
  gamma_surge_active: boolean;
  trailing_stop: number;
  gamma_exit_signal: boolean;
  days_open: number;
  stagnation_warning: boolean;
  stop_loss_hit: boolean;
}

const TradeLedger: React.FC = () => {
  const [trades, setTrades] = useState<Trade[]>([]);
  const [monitorData, setMonitorData] = useState<Record<number, MonitorData>>({});
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editForm, setEditForm] = useState<Partial<Trade>>({});

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const response = await fetch('http://localhost:5002/journal/history');
      const data = await response.json();
      setTrades(data);
      
      // If we have open trades, fetch monitor data
      const hasOpen = data.some((t: Trade) => t.status === 'OPEN');
      if (hasOpen) fetchMonitor();
    } catch (err) {
      console.error('Failed to fetch trade history:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchMonitor = async () => {
    try {
      const response = await fetch('http://localhost:5002/journal/monitor');
      const data: MonitorData[] = await response.json();
      const map: Record<number, MonitorData> = {};
      data.forEach(m => map[m.id] = m);
      setMonitorData(map);
    } catch (err) {
      console.error('Failed to fetch monitor data:', err);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleDeleteTrade = async (tradeId: number) => {
    if (!window.confirm('Are you sure you want to delete this trade entry?')) return;

    try {
      const response = await fetch(`http://localhost:5002/journal/delete/${tradeId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        fetchHistory();
      } else {
        alert('Failed to delete trade');
      }
    } catch (err) {
      console.error('Failed to delete trade:', err);
    }
  };

  const startEditing = (trade: Trade) => {
    setEditingId(trade.id);
    setEditForm({ ...trade });
  };

  const cancelEditing = () => {
    setEditingId(null);
    setEditForm({});
  };

  const handleSaveEdit = async () => {
    if (!editingId) return;

    try {
      const response = await fetch(`http://localhost:5002/journal/update/${editingId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editForm)
      });

      if (response.ok) {
        setEditingId(null);
        fetchHistory();
      } else {
        alert('Failed to update trade');
      }
    } catch (err) {
      console.error('Failed to update trade:', err);
    }
  };

  const handleClosePosition = async (tradeId: number) => {
    const exitPrice = window.prompt('Enter Exit Option Price:');
    if (exitPrice === null || exitPrice === '') return;

    const price = parseFloat(exitPrice);
    if (isNaN(price)) {
      alert('Please enter a valid number');
      return;
    }

    try {
      const response = await fetch(`http://localhost:5002/journal/close/${tradeId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ exit_price: price })
      });

      if (response.ok) {
        fetchHistory();
      } else {
        const errorData = await response.json();
        alert(`Error: ${errorData.message}`);
      }
    } catch (err) {
      console.error('Failed to connect to backend');
    }
  };

  if (loading && trades.length === 0) {
    return (
      <div className="bg-[#0d1421] rounded-2xl border border-gray-800 p-8 flex flex-col items-center justify-center space-y-4">
        <Activity className="animate-spin text-blue-500" size={32} />
        <p className="text-gray-500 font-bold uppercase tracking-widest text-xs">Loading Trade Ledger...</p>
      </div>
    );
  }

  return (
    <section className="bg-[#0d1421] rounded-2xl border border-gray-800 overflow-hidden shadow-2xl">
      <div className="p-6 bg-gray-800/50 border-b border-gray-800 flex justify-between items-center">
        <div className="flex items-center gap-3">
          <div className="bg-blue-600/20 p-2 rounded-lg">
            <Book className="text-blue-500" size={20} />
          </div>
          <div>
            <h2 className="text-sm font-black uppercase tracking-widest text-white">Trade Ledger</h2>
            <p className="text-[10px] text-gray-500 font-bold uppercase tracking-widest">Paper Trading Performance</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 px-3 py-1 bg-gray-900/50 rounded-full border border-gray-700">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
            <span className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Live Monitor Active</span>
          </div>
          <button 
            onClick={async () => {
              setRefreshing(true);
              await fetchHistory();
              setRefreshing(false);
            }}
            disabled={refreshing}
            className="flex items-center gap-1.5 px-3 py-1 bg-blue-600/10 border border-blue-500/20 rounded-full hover:bg-blue-600/20 text-[10px] font-bold text-blue-400 hover:text-blue-300 uppercase tracking-widest transition-all cursor-pointer disabled:opacity-50"
          >
            <Activity className={`h-3 w-3 ${refreshing ? 'animate-spin' : ''}`} />
            {refreshing ? 'PING IN PROGRESS...' : 'PING TRADIER'}
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-gray-900/50 text-gray-500 text-[10px] font-black uppercase tracking-widest border-b border-gray-800">
              <th className="px-6 py-4">Status</th>
              <th className="px-6 py-4">Health / Surge</th>
              <th className="px-6 py-4">Ticker</th>
              <th className="px-6 py-4">Contract</th>
              <th className="px-6 py-4">Efficiency</th>
              <th className="px-6 py-4">Entry / Live</th>
              <th className="px-6 py-4">P/L (%)</th>
              <th className="px-6 py-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800">
            {trades.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-6 py-12 text-center text-gray-600 font-bold uppercase tracking-widest text-xs">
                  No trades recorded in the journal.
                </td>
              </tr>
            ) : (
              trades.map((trade) => {
                const live = monitorData[trade.id];
                const daysInTrade = Math.floor((new Date().getTime() - new Date(trade.timestamp).getTime()) / (1000 * 3600 * 24));
                const isInertiaWarning = trade.status === 'OPEN' && daysInTrade > 5;

                return (
                  <tr key={trade.id} className={`hover:bg-gray-800/30 transition-colors group ${live?.kill_switch ? 'bg-red-500/5' : ''}`}>
                    <td className="px-6 py-4">
                      {editingId === trade.id ? (
                        <select 
                          value={editForm.status}
                          onChange={(e) => setEditForm({...editForm, status: e.target.value as any})}
                          className="bg-gray-950 border border-gray-700 rounded p-1 text-[10px] font-bold text-white uppercase"
                        >
                          <option value="OPEN">Open</option>
                          <option value="CLOSED">Closed</option>
                        </select>
                      ) : (
                        trade.status === 'OPEN' ? (
                          <div className="flex flex-col">
                            <div className="flex items-center gap-2 text-blue-400">
                              <Clock size={14} className="animate-pulse" />
                              <span className="text-[10px] font-bold uppercase tracking-tighter">Open</span>
                            </div>
                            <span className="text-[8px] text-gray-500 font-bold uppercase mt-1">{daysInTrade} Days</span>
                          </div>
                        ) : (
                          <div className="flex items-center gap-2 text-gray-500">
                            <CheckCircle size={14} />
                            <span className="text-[10px] font-bold uppercase tracking-tighter">Closed</span>
                          </div>
                        )
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {trade.status === 'OPEN' && live ? (
                        <div className="flex flex-col gap-1">
                          <div className={`flex items-center gap-2 px-2 py-0.5 rounded-full border text-[8px] font-black uppercase tracking-widest w-fit ${
                            live.stop_loss_hit ? 'bg-red-600/20 border-red-600 text-red-500 animate-bounce' :
                            live.kill_switch ? 'bg-red-600/20 border-red-600 text-red-500 animate-bounce' :
                            live.health_status === 'SELL TO CLOSE' ? 'bg-red-500 text-white border-red-700' :
                            live.health_status === 'GAMMA SURGE' ? 'bg-purple-600/20 border-purple-600 text-purple-400' :
                            live.health_status === 'VULNERABLE' ? 'bg-yellow-600/20 border-yellow-600 text-yellow-500' :
                            'bg-green-600/20 border-green-600 text-green-500'
                          }`}>
                            {live.stop_loss_hit || live.kill_switch ? <ShieldAlert size={10} /> : live.gamma_surge_active ? <Zap size={10} className="animate-pulse" /> : <Heart size={10} />}
                            {live.stop_loss_hit ? 'STOP LOSS HIT' : live.health_status}
                          </div>
                          {live.stagnation_warning && (
                            <div className="flex items-center gap-1 px-2 py-0.5 rounded-full border text-[8px] font-black uppercase tracking-widest w-fit bg-amber-500/10 border-amber-500/60 text-amber-400">
                              <Hourglass size={9} className="animate-pulse" />
                              STAGNANT · {live.days_open}d
                            </div>
                          )}
                          {live.gamma_surge_active && (
                            <span className="text-[7px] font-bold text-purple-400 uppercase tracking-widest ml-1">
                              TS: ${live.trailing_stop.toFixed(2)}
                            </span>
                          )}
                          <span className="text-[9px] font-bold text-gray-500 ml-1">Δ {live.delta}</span>
                        </div>
                      ) : (
                        <span className="text-gray-700 text-[10px]">--</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {editingId === trade.id ? (
                        <input 
                          type="text"
                          value={editForm.ticker}
                          onChange={(e) => setEditForm({...editForm, ticker: e.target.value.toUpperCase()})}
                          className="bg-gray-950 border border-gray-700 rounded p-1 w-20 text-xs font-bold text-white uppercase"
                        />
                      ) : (
                        <span className="text-sm font-black text-white">{trade.ticker}</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {editingId === trade.id ? (
                        <input 
                          type="text"
                          value={editForm.contract_details}
                          onChange={(e) => setEditForm({...editForm, contract_details: e.target.value})}
                          className="bg-gray-950 border border-gray-700 rounded p-1 w-32 text-xs text-white"
                        />
                      ) : (
                        <div className="flex flex-col">
                           <span className="text-xs text-gray-300 font-bold">{trade.contract_details}</span>
                           {isInertiaWarning && (
                             <span className="text-[8px] text-orange-500 font-bold uppercase mt-1 flex items-center gap-1">
                               <Clock size={8} /> Inertia Warning (5+ Days)
                             </span>
                           )}
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {trade.status === 'OPEN' && live ? (
                        <div className="flex items-center gap-1.5">
                          <div className="w-12 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                             <div 
                               className={`h-full rounded-full ${live.efficiency > 1 ? 'bg-purple-500' : 'bg-red-500'}`} 
                               style={{ width: `${Math.min(live.efficiency * 50, 100)}%` }}
                             ></div>
                          </div>
                          <span className="text-[10px] font-bold text-purple-400">{live.efficiency}</span>
                        </div>
                      ) : (
                        <span className="text-gray-700 text-[10px]">--</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {editingId === trade.id ? (
                        <input 
                          type="number"
                          step="0.01"
                          value={editForm.entry_price}
                          onChange={(e) => setEditForm({...editForm, entry_price: parseFloat(e.target.value)})}
                          className="bg-gray-950 border border-gray-700 rounded p-1 w-20 text-xs font-bold text-white"
                        />
                      ) : (
                        <div className="flex flex-col">
                          <span className="text-xs font-bold text-gray-500 uppercase tracking-tighter">Entry: ${trade.entry_price.toFixed(2)}</span>
                          {trade.status === 'OPEN' && live && (
                            <span className="text-sm font-black text-blue-400">Live: ${live.current_price.toFixed(2)}</span>
                          )}
                          {trade.status === 'CLOSED' && (
                            <span className="text-sm font-black text-gray-400">Exit: ${trade.exit_price?.toFixed(2)}</span>
                          )}
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {editingId === trade.id ? (
                        <span className="text-gray-600 text-sm">--</span>
                      ) : (
                        (() => {
                          const pl = trade.status === 'OPEN' ? live?.unrealized_pl : trade.final_pl;
                          if (pl === undefined || pl === null) return <span className="text-gray-600 text-sm">--</span>;
                          return (
                            <div className={`flex items-center gap-1 font-black text-sm ${
                              pl >= 0 ? 'text-green-500' : 'text-red-500'
                            }`}>
                              {pl >= 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                              {pl > 0 ? '+' : ''}{pl.toFixed(2)}%
                              {trade.status === 'OPEN' && <span className="text-[8px] opacity-50 ml-1">UNREALIZED</span>}
                            </div>
                          );
                        })()
                      )}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex justify-end items-center gap-2">
                        {editingId === trade.id ? (
                          <>
                            <button
                              onClick={handleSaveEdit}
                              className="p-1 text-green-500 hover:text-green-400 transition-colors"
                              title="Save Changes"
                            >
                              <Check size={18} />
                            </button>
                            <button
                              onClick={cancelEditing}
                              className="p-1 text-gray-500 hover:text-gray-400 transition-colors"
                              title="Cancel Edit"
                            >
                              <X size={18} />
                            </button>
                          </>
                        ) : (
                          <>
                            {trade.status === 'OPEN' && (
                              <button
                                onClick={() => handleClosePosition(trade.id)}
                                className={`px-3 py-1 rounded border text-[10px] font-black uppercase tracking-widest transition-all mr-2 ${
                                  live?.stop_loss_hit || live?.gamma_exit_signal || live?.kill_switch
                                    ? 'bg-red-600 text-white border-red-700 animate-pulse' 
                                    : 'bg-red-500/10 hover:bg-red-500 text-red-500 hover:text-white border-red-500/20'
                                }`}
                              >
                                {live?.stop_loss_hit ? 'STOP HIT' : live?.gamma_exit_signal ? 'SURGE EXIT' : live?.kill_switch ? 'KILL NOW' : 'Close'}
                              </button>
                            )}
                            <button
                              onClick={() => startEditing(trade)}
                              className="p-1 text-gray-500 hover:text-blue-500 transition-colors"
                              title="Edit Trade"
                            >
                              <Edit2 size={16} />
                            </button>
                            <button
                              onClick={() => handleDeleteTrade(trade.id)}
                              className="p-1 text-gray-500 hover:text-red-500 transition-colors"
                              title="Delete Trade"
                            >
                              <Trash2 size={16} />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
};

export default TradeLedger;
