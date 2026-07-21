import sqlite3
import os
from datetime import datetime

DB_PATH = "trades.db"

def init_db():
    """
    Initializes the SQLite database and creates the paper_trades table if it doesn't exist.
    
    Quant Reasoning:
    A local ledger is essential for backtesting and performance tracking. 
    Storing the 'setup_context' (RS, Volume, Squeeze) alongside the trade allows 
    for post-trade analysis of which signals lead to the highest expectancy.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS paper_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            ticker TEXT NOT NULL,
            occ_symbol TEXT,
            contract_details TEXT,
            entry_price REAL,
            exit_price REAL,
            target_price REAL,
            stop_loss REAL,
            setup_context TEXT,
            status TEXT DEFAULT 'OPEN',
            final_pl REAL
        )
    ''')
    
    # Migrations
    try:
        cursor.execute('ALTER TABLE paper_trades ADD COLUMN exit_price REAL')
    except sqlite3.OperationalError: pass
    
    try:
        cursor.execute('ALTER TABLE paper_trades ADD COLUMN occ_symbol TEXT')
    except sqlite3.OperationalError: pass

    try:
        cursor.execute('ALTER TABLE paper_trades ADD COLUMN gamma_surge_active INTEGER DEFAULT 0')
    except sqlite3.OperationalError: pass

    try:
        cursor.execute('ALTER TABLE paper_trades ADD COLUMN high_water_mark REAL DEFAULT 0.0')
    except sqlite3.OperationalError: pass

    try:
        cursor.execute('ALTER TABLE paper_trades ADD COLUMN last_gamma REAL DEFAULT 0.0')
    except sqlite3.OperationalError: pass
    
    conn.commit()
    conn.close()

def log_trade(ticker, contract_details, entry_price, target_price, stop_loss, setup_context, occ_symbol=None):
    """Logs a new paper trade to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Initialize high_water_mark with entry_price
    cursor.execute('''
        INSERT INTO paper_trades 
        (ticker, contract_details, entry_price, target_price, stop_loss, setup_context, occ_symbol, high_water_mark)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (ticker, contract_details, entry_price, target_price, stop_loss, setup_context, occ_symbol, entry_price))
    
    conn.commit()
    conn.close()

def log_completed_trade(ticker, contract_details, entry_price, exit_price, setup_context, occ_symbol=None):
    """Logs a trade that has already been closed."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    final_pl = ((exit_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0
    
    cursor.execute('''
        INSERT INTO paper_trades 
        (ticker, contract_details, entry_price, exit_price, setup_context, status, final_pl, occ_symbol, high_water_mark)
        VALUES (?, ?, ?, ?, ?, 'CLOSED', ?, ?, ?)
    ''', (ticker, contract_details, entry_price, exit_price, setup_context, round(final_pl, 2), occ_symbol, exit_price))
    
    conn.commit()
    conn.close()

def delete_all_trades():
    """Wipes the entire trade history."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM paper_trades')
    conn.commit()
    conn.close()

def delete_trade(trade_id):
    """Deletes a specific trade by ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM paper_trades WHERE id = ?', (trade_id,))
    conn.commit()
    conn.close()

def update_trade(trade_id, ticker, contract_details, entry_price, target_price, stop_loss, exit_price, setup_context, status, occ_symbol=None, gamma_surge_active=0, high_water_mark=0.0, last_gamma=0.0):
    """Updates an existing paper trade."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Calculate final P/L if exiting
    final_pl = None
    if status == 'CLOSED' and entry_price and exit_price:
        final_pl = ((exit_price - entry_price) / entry_price) * 100
        
    cursor.execute('''
        UPDATE paper_trades 
        SET ticker = ?, contract_details = ?, entry_price = ?, target_price = ?, stop_loss = ?, 
            exit_price = ?, setup_context = ?, status = ?, final_pl = ?, occ_symbol = ?,
            gamma_surge_active = ?, high_water_mark = ?, last_gamma = ?
        WHERE id = ?
    ''', (ticker, contract_details, entry_price, target_price, stop_loss, exit_price, setup_context, status, final_pl, occ_symbol, gamma_surge_active, high_water_mark, last_gamma, trade_id))
    
    conn.commit()
    conn.close()

def update_gamma_surge_state(trade_id, high_water_mark, gamma_surge_active, last_gamma=0.0):
    """
    Persists the updated high water mark, gamma surge status, and last gamma reading.
    
    Quant Reasoning:
    In Phase 11, we transition from static monitoring to dynamic trailing stops.
    This function ensures that even if the server restarts, we remember the 
    highest recorded price and whether we are in 'Surge Mode'.
    Tracking last_gamma allows us to calculate Gamma Velocity.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE paper_trades
        SET high_water_mark = ?, gamma_surge_active = ?, last_gamma = ?
        WHERE id = ?
    ''', (high_water_mark, gamma_surge_active, last_gamma, trade_id))
    
    conn.commit()
    conn.close()

def close_trade(trade_id, exit_price):
    """
    Closes an open trade, records the exit price, and calculates the final P/L.
    
    Quant Reasoning:
    Closing a trade is the 'Moment of Truth'. We calculate the final P/L 
    relative to the entry price to quantify the trade's performance.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # First, get the entry_price to calculate final_pl
    cursor.execute('SELECT entry_price FROM paper_trades WHERE id = ?', (trade_id,))
    row = cursor.fetchone()
    
    if row:
        entry_price = row[0]
        # Calculate Percentage P/L: ((Exit - Entry) / Entry) * 100
        final_pl = ((exit_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0
        
        cursor.execute('''
            UPDATE paper_trades 
            SET status = 'CLOSED', exit_price = ?, final_pl = ?
            WHERE id = ?
        ''', (exit_price, round(final_pl, 2), trade_id))
        
        conn.commit()
    
    conn.close()

def resolve_trade(trade_id, exit_price, status='CLOSED'):
    """
    Safely resolves a trade without overwriting other fields (Hub Forward Testing).
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # First, get the entry_price to calculate final_pl
    cursor.execute('SELECT entry_price FROM paper_trades WHERE id = ?', (trade_id,))
    row = cursor.fetchone()
    
    if row:
        entry_price = row[0]
        # Calculate Percentage P/L: ((Exit - Entry) / Entry) * 100
        final_pl = ((exit_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0
        
        cursor.execute('''
            UPDATE paper_trades 
            SET status = ?, exit_price = ?, final_pl = ?
            WHERE id = ?
        ''', (status, exit_price, round(final_pl, 2), trade_id))
        
        if cursor.rowcount == 0:
            conn.close()
            raise ValueError(f"Trade {trade_id} not found for update")

        conn.commit()
    else:
        conn.close()
        raise ValueError(f"Trade {trade_id} not found")
    
    conn.close()

def get_trade_by_id(trade_id):
    """Fetches a specific trade by ID."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM paper_trades WHERE id = ?', (trade_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_trade_history():
    """Fetches all trades from the database, sorted by timestamp descending."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM paper_trades ORDER BY timestamp DESC')
    rows = cursor.fetchall()
    
    trades = [dict(row) for row in rows]
    
    conn.close()
    return trades
