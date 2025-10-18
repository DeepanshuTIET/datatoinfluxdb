"""
Async Kite Connect to InfluxDB Data Fetcher
Fetches 1-minute historical data and stores directly into InfluxDB with async operations
"""

import asyncio
import os
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any
from kiteconnect import KiteConnect
from config import API_KEY, API_SECRET
from influxdb_storage_async import AsyncInfluxDBStorage

class AsyncKiteToInfluxDBFetcher:
    def __init__(self):
        """Initialize the async Kite to InfluxDB fetcher"""
        self.kite = None
        self.instruments = None
        self.stocks = []
        self.influxdb = AsyncInfluxDBStorage()
        
    def authenticate(self):
        """Authenticate with Kite Connect using saved tokens"""
        try:
            # Try to load existing tokens
            if os.path.exists('kite_tokens.txt'):
                with open('kite_tokens.txt', 'r') as f:
                    tokens = {}
                    for line in f:
                        if '=' in line:
                            key, value = line.strip().split('=', 1)
                            tokens[key] = value
                
                self.kite = KiteConnect(api_key=API_KEY)
                self.kite.set_access_token(tokens['access_token'])
                print("[OK] Authentication successful using saved tokens")
                return True
            else:
                print("[ERROR] No saved tokens found. Please run auth.py first")
                return False
        except Exception as e:
            print(f"[ERROR] Authentication failed: {e}")
            return False
    
    async def connect_influxdb(self):
        """Connect to InfluxDB asynchronously"""
        if not await self.influxdb.connect():
            return False
        
        # Test connection
        if not await self.influxdb.test_connection():
            return False
        
        return True
    
    def load_stocks(self, stocks_file="stocks.txt"):
        """Load stock symbols from file"""
        try:
            with open(stocks_file, 'r') as f:
                self.stocks = [line.strip() for line in f if line.strip()]
            print(f"[OK] Loaded {len(self.stocks)} stocks: {', '.join(self.stocks)}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to load stocks: {e}")
            return False
    
    def get_instruments(self):
        """Get all instruments and filter for our stocks"""
        try:
            print("[INFO] Fetching instruments list...")
            self.instruments = self.kite.instruments("NSE")
            
            # Filter for our stocks
            stock_instruments = []
            for stock in self.stocks:
                matching = [inst for inst in self.instruments 
                           if inst['tradingsymbol'] == stock and inst['instrument_type'] == 'EQ']
                if matching:
                    stock_instruments.extend(matching)
                    print(f"[OK] Found {stock}: {matching[0]['instrument_token']}")
                else:
                    print(f"[WARNING] Stock {stock} not found in NSE instruments")
            
            self.instruments = stock_instruments
            print(f"[OK] Found {len(self.instruments)} matching instruments")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to get instruments: {e}")
            return False
    
    def get_historical_data(self, instrument_token, from_date, to_date, interval="minute"):
        """Fetch historical data for a single instrument"""
        try:
            print(f"[INFO] Fetching data for token {instrument_token} from {from_date} to {to_date}")
            
            # Format dates for API
            from_str = from_date.strftime("%Y-%m-%d %H:%M:%S")
            to_str = to_date.strftime("%Y-%m-%d %H:%M:%S")
            
            # Fetch data
            data = self.kite.historical_data(
                instrument_token=instrument_token,
                from_date=from_str,
                to_date=to_str,
                interval=interval
            )
            
            if data:
                print(f"[OK] Fetched {len(data)} records")
                return data
            else:
                print(f"[WARNING] No data returned for token {instrument_token}")
                return []
                
        except Exception as e:
            print(f"[ERROR] Failed to fetch data for token {instrument_token}: {e}")
            return []
    
    async def fetch_stock_data_by_years(self, symbol: str, token: int, start_year: int, end_year: int, interval: str = "minute") -> int:
        """Fetch historical data for a single stock and store in InfluxDB by years asynchronously"""
        print(f"\n[INFO] Processing {symbol} (Token: {token})")
        
        # Check what years are already stored
        stored_years = await self.influxdb.get_stored_years(symbol)
        print(f"[INFO] Already stored years for {symbol}: {stored_years}")
        
        # Start timing for this stock
        stock_start_time = time.time()
        
        total_stored = 0
        data_batches = []
        
        for year in range(start_year, end_year + 1):
            # Skip if already stored
            if year in stored_years:
                print(f"[SKIP] Year {year} already stored for {symbol}")
                continue
            
            print(f"\n[INFO] Fetching data for {symbol} - Year {year}")
            
            # Define year boundaries
            year_start = datetime(year, 1, 1)
            year_end = datetime(year, 12, 31, 23, 59, 59)
            
            # Don't fetch future data
            if year_start > datetime.now():
                print(f"[SKIP] Year {year} is in the future")
                continue
            
            # Adjust end date if it's the current year
            if year == datetime.now().year:
                year_end = datetime.now()
            
            # Fetch data in chunks to avoid API limits
            current_date = year_start
            all_data = []
            
            while current_date < year_end:
                # Fetch data for 30 days at a time
                chunk_end = min(current_date + timedelta(days=30), year_end)
                
                print(f"[INFO] Fetching chunk: {current_date.date()} to {chunk_end.date()}")
                
                chunk_data = self.get_historical_data(token, current_date, chunk_end, interval)
                if chunk_data:
                    all_data.extend(chunk_data)
                
                # Move to next chunk
                current_date = chunk_end
                
                # Rate limiting - wait between requests
                await asyncio.sleep(0.1)
            
            # Prepare data batch for async storage
            if all_data:
                data_batches.append({
                    'symbol': symbol,
                    'year': year,
                    'data': all_data
                })
        
        # Store all data batches asynchronously
        if data_batches:
            print(f"[INFO] Storing {len(data_batches)} data batches for {symbol}...")
            success = await self.influxdb.store_historical_data_batch(data_batches)
            if success:
                total_stored = len(data_batches)
        
        # Calculate and display timing
        stock_end_time = time.time()
        stock_duration = stock_end_time - stock_start_time
        
        print(f"[OK] Completed {symbol} - Stored {total_stored} year measurements")
        print(f"[TIMING] {symbol} took {stock_duration:.2f} seconds ({stock_duration/60:.2f} minutes)")
        return total_stored
    
    async def fetch_all_stocks_to_influxdb(self, start_year: int = None, end_year: int = None, interval: str = "minute") -> bool:
        """Fetch historical data for all stocks and store in InfluxDB asynchronously"""
        if not self.instruments:
            print("[ERROR] No instruments loaded. Run get_instruments() first")
            return False
        
        # Set default year range (last 5 years)
        if start_year is None:
            start_year = datetime.now().year - 5
        if end_year is None:
            end_year = datetime.now().year
        
        print(f"[INFO] Fetching data from {start_year} to {end_year}")
        print(f"[INFO] This will create InfluxDB measurements: symbol_1m_year_historical")
        print(f"[INFO] Each symbol will have {(end_year - start_year + 1)} measurements")
        
        # Start overall timing
        overall_start_time = time.time()
        
        # Create tasks for all stocks
        tasks = []
        for instrument in self.instruments:
            symbol = instrument['tradingsymbol']
            token = instrument['instrument_token']
            
            task = self.fetch_stock_data_by_years(symbol, token, start_year, end_year, interval)
            tasks.append(task)
        
        # Execute all tasks concurrently
        print(f"[INFO] Starting async processing for {len(tasks)} stocks...")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Calculate and display overall timing
        overall_end_time = time.time()
        overall_duration = overall_end_time - overall_start_time
        
        # Count successful results
        total_measurements = sum(result for result in results if isinstance(result, int))
        successful_stocks = sum(1 for result in results if isinstance(result, int) and result > 0)
        
        print(f"\n[SUCCESS] Async InfluxDB data fetching completed!")
        print(f"[INFO] Total measurements created: {total_measurements}")
        print(f"[INFO] Successful stocks: {successful_stocks}/{len(self.instruments)}")
        print(f"[TIMING] Total time taken: {overall_duration:.2f} seconds ({overall_duration/60:.2f} minutes)")
        
        # Print summary
        await self.influxdb.print_data_summary()
        
        return True

async def main():
    """Main async function"""
    print("=" * 80)
    print("Async Kite Connect to InfluxDB Data Fetcher")
    print("=" * 80)
    
    # Initialize fetcher
    fetcher = AsyncKiteToInfluxDBFetcher()
    
    # Authenticate with Kite
    if not fetcher.authenticate():
        print("\n[ERROR] Kite authentication failed. Please run auth.py first")
        return
    
    # Connect to InfluxDB
    if not await fetcher.connect_influxdb():
        print("\n[ERROR] InfluxDB connection failed. Check your configuration")
        return
    
    # Load stocks
    if not fetcher.load_stocks():
        print("\n[ERROR] Failed to load stocks")
        return
    
    # Get instruments
    if not fetcher.get_instruments():
        print("\n[ERROR] Failed to get instruments")
        return
    
    # Set year range (last 5 years)
    current_year = datetime.now().year
    start_year = current_year - 5
    end_year = current_year
    
    print(f"\n[INFO] About to fetch 1-minute historical data for {len(fetcher.instruments)} stocks")
    print(f"[INFO] Data will be stored in InfluxDB with measurements: symbol_1m_year_historical")
    print(f"[INFO] Will fetch data from {start_year} to {end_year} (last 5 years)")
    print(f"[INFO] Each symbol will have {(end_year - start_year + 1)} measurements in InfluxDB")
    print("[INFO] Using async operations for better performance...")
    print("[INFO] This may take a while due to API rate limits...")
    
    confirm = input("\nProceed? (y/n): ").lower()
    if confirm != 'y':
        print("Operation cancelled")
        return
    
    # Fetch data
    print("\n[INFO] Starting async InfluxDB data fetch...")
    await fetcher.fetch_all_stocks_to_influxdb(start_year=start_year, end_year=end_year, interval="minute")
    
    print("\n[SUCCESS] Async InfluxDB data fetching completed!")
    print("[INFO] Data is now stored in InfluxDB with proper measurement naming")
    print("[INFO] Use Grafana or InfluxDB queries to visualize the data")

if __name__ == "__main__":
    asyncio.run(main())
