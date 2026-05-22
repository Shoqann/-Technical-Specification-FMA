import pandas as pd
import sqlite3
import re
import os

def calculate_checksum(bin_str):
    if not bin_str or len(bin_str) != 12:
        return -1
    try:
        weights = [1, 2, 3, 4, 5, 6, 7, 8, 9, 3, 4]
        total = sum(int(bin_str[i]) * weights[i] for i in range(11))
        remainder = total % 11
        if remainder == 10:
            remainder = 0
        return remainder
    except:
        return -1

def validate_bin(bin_str):
    if not isinstance(bin_str, str):
        bin_str = str(bin_str)
    
    if not re.match(r'^\d{12}$', bin_str):
        return False
    
    calculated = calculate_checksum(bin_str)
    actual = int(bin_str[11])
    
    return calculated == actual

def normalize_date(date_str):
    try:
        return pd.to_datetime(date_str).strftime('%Y-%m-%d')
    except:
        return None

def clean_data(df):
    original_count = len(df)
    
    print(f"Original rows: {original_count}")
    
    df['valid_sender'] = df['sender_id'].apply(validate_bin)
    df['valid_receiver'] = df['receiver_id'].apply(validate_bin)
    
    valid_sender_pct = df['valid_sender'].sum() / original_count * 100
    valid_receiver_pct = df['valid_receiver'].sum() / original_count * 100
    
    print(f"Valid sender IDs: {df['valid_sender'].sum()} ({valid_sender_pct:.1f}%)")
    print(f"Valid receiver IDs: {df['valid_receiver'].sum()} ({valid_receiver_pct:.1f}%)")
    
    df = df[df['valid_sender'] & df['valid_receiver']]
    after_validation = len(df)
    print(f"After validation: {after_validation}")
    
    df['date'] = df['date'].apply(normalize_date)
    df = df.dropna(subset=['date'])
    after_dates = len(df)
    print(f"After date normalization: {after_dates}")
    
    df = df.drop_duplicates()
    after_dedup = len(df)
    print(f"After deduplication: {after_dedup}")
    
    df = df.drop(['valid_sender', 'valid_receiver'], axis=1)
    
    stats = {
        'original': original_count,
        'after_validation': after_validation,
        'after_dates': after_dates,
        'after_dedup': after_dedup,
        'final': len(df),
        'valid_bin_pct': round(after_validation / original_count * 100, 2)
    }
    
    return df, stats

def main():
    if not os.path.exists('data/transactions.csv'):
        print("Please run: python scripts/generate_data.py first")
        return
    
    print("Loading data...")
    df = pd.read_csv('data/transactions.csv')
    
    df_clean, stats = clean_data(df)
    
    conn = sqlite3.connect('counterparty.db')
    df_clean.to_sql('transactions', conn, if_exists='replace', index=True, index_label='id')
    
    conn.execute('CREATE INDEX IF NOT EXISTS idx_sender ON transactions(sender_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_receiver ON transactions(receiver_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_date ON transactions(date)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_description ON transactions(description)')
    
    conn.close()
    
    print(f"\n{'='*40}")
    print("CLEANING SUMMARY")
    print(f"{'='*40}")
    print(f"Original rows: {stats['original']}")
    print(f"After validation: {stats['after_validation']}")
    print(f"After dates: {stats['after_dates']}")
    print(f"After dedup: {stats['after_dedup']}")
    print(f"Final rows: {stats['final']}")
    print(f"Valid BIN/IIN: {stats['valid_bin_pct']}%")
    print(f"{'='*40}")
    print("\nData loaded to counterparty.db")

if __name__ == "__main__":
    main()