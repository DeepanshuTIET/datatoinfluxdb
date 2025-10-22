"""
Multithreaded Kite Connect to InfluxDB Data Fetcher
Fetches 1-minute historical data and stores directly into InfluxDB using multithreading
Each stock is processed in a separate thread for parallel execution
"""

import os
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from kiteconnect import KiteConnect
from config import API_KEY, API_SECRET
from influxdb_storage import InfluxDBStorage

# Thread-safe lock for printing
print_lock = Lock()

def thread_safe_print(message):
    """Thread-safe print function"""
    with print_lock:
        print(message)

class ThreadedKiteToInfluxDBFetcher:
    def __init__(self, max_workers=3):
        """
        Initialize the threaded Kite to InfluxDB fetcher
        
        Args:
            max_workers: Maximum number of concurrent threads (default: 3)
        """
        self.kite = None
        self.instruments = None
        self.stocks = []
        self.max_workers = max_workers
        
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
            
            return data if data else []
                
        except Exception as e:
            thread_safe_print(f"[ERROR] Failed to fetch data for token {instrument_token}: {e}")
            return []
    
    def store_data_in_batches(self, influxdb, symbol, year, all_data, batch_size=5000):
        """
        Store data in smaller batches to avoid connection issues
        
        Args:
            influxdb: InfluxDB storage instance
            symbol: Stock symbol
            year: Year of data
            all_data: All data records
            batch_size: Number of records per batch
            
        Returns:
            bool: Success status
        """
        try:
            total_records = len(all_data)
            thread_safe_print(f"[INFO] {symbol}: Storing {total_records} records for year {year} in batches of {batch_size}")
            
            for i in range(0, total_records, batch_size):
                batch = all_data[i:i + batch_size]
                batch_num = (i // batch_size) + 1
                total_batches = (total_records + batch_size - 1) // batch_size
                
                # Retry logic for each batch
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        if influxdb.store_historical_data(symbol, year, batch):
                            thread_safe_print(f"[OK] {symbol}: Batch {batch_num}/{total_batches} stored ({len(batch)} records)")
                            break
                        else:
                            if attempt < max_retries - 1:
                                thread_safe_print(f"[RETRY] {symbol}: Batch {batch_num} failed, retrying...")
                                time.sleep(2)
                            else:
                                thread_safe_print(f"[ERROR] {symbol}: Batch {batch_num} failed after {max_retries} attempts")
                                return False
                    except Exception as e:
                        if attempt < max_retries - 1:
                            thread_safe_print(f"[RETRY] {symbol}: Batch {batch_num} error: {str(e)[:100]}, retrying...")
                            time.sleep(2)
                            # Reconnect to InfluxDB
                            try:
                                influxdb.connect()
                            except:
                                pass
                        else:
                            thread_safe_print(f"[ERROR] {symbol}: Batch {batch_num} failed permanently: {str(e)[:100]}")
                            return False
                
                # Small delay between batches to avoid overwhelming InfluxDB
                time.sleep(0.2)
            
            thread_safe_print(f"[SUCCESS] {symbol}: All {total_batches} batches stored for year {year}")
            return True
            
        except Exception as e:
            thread_safe_print(f"[ERROR] {symbol}: Batch storage failed: {str(e)[:100]}")
            return False
    
    def process_single_stock(self, symbol, token, start_year, end_year, interval="minute"):
        """
        Process a single stock - fetch and store data immediately
        This function is called in a separate thread for each stock
        
        Args:
            symbol: Stock symbol
            token: Instrument token
            start_year: Start year for data fetch
            end_year: End year for data fetch
            interval: Data interval (default: "minute")
            
        Returns:
            dict: Processing result with symbol, status, and metrics
        """
        # Create a separate InfluxDB connection for this thread
        influxdb = InfluxDBStorage()
        
        try:
            thread_safe_print(f"\n[THREAD] Starting processing for {symbol} (Token: {token})")
            
            # Connect to InfluxDB with retry
            max_connect_retries = 3
            connected = False
            for attempt in range(max_connect_retries):
                if influxdb.connect():
                    connected = True
                    break
                else:
                    if attempt < max_connect_retries - 1:
                        thread_safe_print(f"[RETRY] {symbol}: InfluxDB connection failed, retrying...")
                        time.sleep(2)
            
            if not connected:
                thread_safe_print(f"[ERROR] {symbol}: Failed to connect to InfluxDB after {max_connect_retries} attempts")
                return {
                    'symbol': symbol,
                    'success': False,
                    'error': 'InfluxDB connection failed',
                    'measurements_stored': 0,
                    'duration': 0
                }
            
            # Start timing for this stock
            stock_start_time = time.time()
            
            # Check what years are already stored
            stored_years = influxdb.get_stored_years(symbol)
            thread_safe_print(f"[INFO] {symbol}: Already stored years: {stored_years}")
            
            total_stored = 0
            
            for year in range(start_year, end_year + 1):
                # Skip if already stored
                if year in stored_years:
                    thread_safe_print(f"[SKIP] {symbol}: Year {year} already stored")
                    continue
                
                thread_safe_print(f"\n[INFO] {symbol}: Fetching data for year {year}")
                
                # Define year boundaries
                year_start = datetime(year, 1, 1)
                year_end = datetime(year, 12, 31, 23, 59, 59)
                
                # Don't fetch future data
                if year_start > datetime.now():
                    thread_safe_print(f"[SKIP] {symbol}: Year {year} is in the future")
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
                    
                    thread_safe_print(f"[INFO] {symbol}: Fetching chunk {current_date.date()} to {chunk_end.date()}")
                    
                    chunk_data = self.get_historical_data(token, current_date, chunk_end, interval)
                    if chunk_data:
                        all_data.extend(chunk_data)
                        thread_safe_print(f"[OK] {symbol}: Fetched {len(chunk_data)} records")
                    
                    # Move to next chunk
                    current_date = chunk_end
                    
                    # Rate limiting - wait between requests
                    time.sleep(0.2)
                
                # Store data for this year in InfluxDB immediately (in batches)
                if all_data:
                    if self.store_data_in_batches(influxdb, symbol, year, all_data, batch_size=5000):
                        total_stored += 1
                        thread_safe_print(f"[SUCCESS] {symbol}: Year {year} complete ({len(all_data)} total records)")
                    else:
                        thread_safe_print(f"[ERROR] {symbol}: Failed to store year {year}")
                else:
                    thread_safe_print(f"[WARNING] {symbol}: No data collected for year {year}")
            
            # Calculate and display timing
            stock_end_time = time.time()
            stock_duration = stock_end_time - stock_start_time
            
            thread_safe_print(f"[COMPLETE] {symbol}: Stored {total_stored} year measurements in {stock_duration:.2f}s ({stock_duration/60:.2f}m)")
            
            return {
                'symbol': symbol,
                'success': True,
                'measurements_stored': total_stored,
                'duration': stock_duration
            }
            
        except Exception as e:
            thread_safe_print(f"[ERROR] {symbol}: Processing failed - {str(e)[:200]}")
            return {
                'symbol': symbol,
                'success': False,
                'error': str(e)[:200],
                'measurements_stored': 0,
                'duration': 0
            }
        finally:
            # Close InfluxDB connection for this thread
            try:
                influxdb.close()
            except:
                pass
    
    def fetch_all_stocks_to_influxdb(self, start_year=None, end_year=None, interval="minute"):
        """
        Fetch historical data for all stocks using multithreading
        Each stock is processed in a separate thread for parallel execution
        
        Args:
            start_year: Start year (default: 5 years ago)
            end_year: End year (default: current year)
            interval: Data interval (default: "minute")
            
        Returns:
            bool: True if successful
        """
        if not self.instruments:
            print("[ERROR] No instruments loaded. Run get_instruments() first")
            return False
        
        # Set default year range (last 5 years)
        if start_year is None:
            start_year = datetime.now().year - 5
        if end_year is None:
            end_year = datetime.now().year
        
        print(f"\n[INFO] Fetching data from {start_year} to {end_year}")
        print(f"[INFO] Using {self.max_workers} concurrent threads")
        print(f"[INFO] This will create InfluxDB measurements: symbol_1m_year_historical")
        print(f"[INFO] Each symbol will have up to {(end_year - start_year + 1)} measurements")
        print(f"[INFO] Processing {len(self.instruments)} stocks in parallel")
        print("[INFO] Data will be stored immediately as each stock is fetched")
        
        # Start overall timing
        overall_start_time = time.time()
        
        # Process all stocks using ThreadPoolExecutor
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_stock = {}
            for instrument in self.instruments:
                symbol = instrument['tradingsymbol']
                token = instrument['instrument_token']
                
                future = executor.submit(
                    self.process_single_stock,
                    symbol, token, start_year, end_year, interval
                )
                future_to_stock[future] = symbol
            
            # Process completed tasks as they finish
            print(f"\n[INFO] All threads started. Waiting for completion...")
            print("[INFO] Results will be displayed as each stock completes\n")
            
            for future in as_completed(future_to_stock):
                symbol = future_to_stock[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    thread_safe_print(f"[ERROR] {symbol}: Thread exception - {e}")
                    results.append({
                        'symbol': symbol,
                        'success': False,
                        'error': str(e),
                        'measurements_stored': 0,
                        'duration': 0
                    })
        
        # Calculate and display overall timing
        overall_end_time = time.time()
        overall_duration = overall_end_time - overall_start_time
        
        # Print summary
        print("\n" + "=" * 80)
        print("MULTITHREADED PROCESSING SUMMARY")
        print("=" * 80)
        
        successful_stocks = [r for r in results if r['success']]
        failed_stocks = [r for r in results if not r['success']]
        total_measurements = sum(r['measurements_stored'] for r in results)
        
        print(f"\n[RESULTS]")
        print(f"  Total stocks processed: {len(results)}")
        print(f"  Successful: {len(successful_stocks)}")
        print(f"  Failed: {len(failed_stocks)}")
        print(f"  Total measurements stored: {total_measurements}")
        print(f"  Total time: {overall_duration:.2f}s ({overall_duration/60:.2f}m)")
        
        if successful_stocks:
            print(f"\n[SUCCESSFUL STOCKS]")
            for result in sorted(successful_stocks, key=lambda x: x['symbol']):
                print(f"  ✓ {result['symbol']}: {result['measurements_stored']} measurements in {result['duration']:.2f}s")
        
        if failed_stocks:
            print(f"\n[FAILED STOCKS]")
            for result in sorted(failed_stocks, key=lambda x: x['symbol']):
                error = result.get('error', 'Unknown error')
                print(f"  ✗ {result['symbol']}: {error}")
        
        # Print time savings
        avg_time_per_stock = sum(r['duration'] for r in successful_stocks) / len(successful_stocks) if successful_stocks else 0
        estimated_sequential_time = avg_time_per_stock * len(self.instruments)
        time_saved = estimated_sequential_time - overall_duration
        
        print(f"\n[PERFORMANCE]")
        print(f"  Average time per stock: {avg_time_per_stock:.2f}s")
        print(f"  Estimated sequential time: {estimated_sequential_time:.2f}s ({estimated_sequential_time/60:.2f}m)")
        print(f"  Actual parallel time: {overall_duration:.2f}s ({overall_duration/60:.2f}m)")
        print(f"  Time saved: {time_saved:.2f}s ({time_saved/60:.2f}m)")
        print(f"  Speedup: {estimated_sequential_time/overall_duration:.2f}x")
        
        print("=" * 80)
        
        # Print InfluxDB data summary
        print("\n[INFO] Fetching final data summary from InfluxDB...")
        temp_influx = InfluxDBStorage()
        if temp_influx.connect():
            temp_influx.print_data_summary()
            temp_influx.close()
        
        return len(successful_stocks) > 0

def main():
    """Main function"""
    print("=" * 80)
    print("Multithreaded Kite Connect to InfluxDB Data Fetcher")
    print("=" * 80)
    
    # Get number of threads from user (default: 3)
    print("\n[CONFIG] How many concurrent threads to use?")
    print("[INFO] Recommended: 2-5 threads (to avoid overwhelming InfluxDB)")
    print("[WARNING] Too many threads may cause connection errors!")
    try:
        max_workers_input = input("Enter number of threads (default: 3): ").strip()
        max_workers = int(max_workers_input) if max_workers_input else 3
        max_workers = max(1, min(max_workers, 10))  # Limit between 1 and 10
    except ValueError:
        max_workers = 3
        print(f"[INFO] Using default: {max_workers} threads")
    
    # Initialize fetcher
    fetcher = ThreadedKiteToInfluxDBFetcher(max_workers=max_workers)
    
    # Authenticate with Kite
    if not fetcher.authenticate():
        print("\n[ERROR] Kite authentication failed. Please run auth.py first")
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
    print(f"[INFO] Using {max_workers} concurrent threads for parallel processing")
    print(f"[INFO] Data will be stored in InfluxDB with measurements: symbol_1m_year_historical")
    print(f"[INFO] Will fetch data from {start_year} to {end_year} (last 5 years)")
    print(f"[INFO] Each symbol will have up to {(end_year - start_year + 1)} measurements in InfluxDB")
    print("[INFO] Each stock will be stored immediately after fetching (not waiting for all stocks)")
    print("[INFO] This may take a while due to API rate limits...")
    
    confirm = input("\nProceed? (y/n): ").lower()
    if confirm != 'y':
        print("Operation cancelled")
        return
    
    # Fetch data using multithreading
    print("\n[INFO] Starting multithreaded data fetch...")
    success = fetcher.fetch_all_stocks_to_influxdb(
        start_year=start_year,
        end_year=end_year,
        interval="minute"
    )
    
    if success:
        print("\n[SUCCESS] Multithreaded InfluxDB data fetching completed!")
        print("[INFO] Data is now stored in InfluxDB with proper measurement naming")
        print("[INFO] Use Grafana or InfluxDB queries to visualize the data")
    else:
        print("\n[ERROR] Data fetching completed with errors. Check the summary above.")

if __name__ == "__main__":
    main()

