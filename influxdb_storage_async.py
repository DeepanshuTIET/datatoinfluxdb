"""
Async InfluxDB Storage for Kite Connect Data
Stores historical data directly into InfluxDB with async operations for better performance
"""

import asyncio
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import ASYNCHRONOUS
from config import INFLUX_URL, INFLUX_TOKEN, INFLUX_ORG, INFLUX_BUCKET

class AsyncInfluxDBStorage:
    def __init__(self):
        """Initialize async InfluxDB connection"""
        self.client = None
        self.write_api = None
        self.query_api = None
        self.bucket = INFLUX_BUCKET
        self.org = INFLUX_ORG
        
    async def connect(self):
        """Connect to InfluxDB asynchronously"""
        try:
            self.client = InfluxDBClient(
                url=INFLUX_URL,
                token=INFLUX_TOKEN,
                org=self.org
            )
            
            # Test connection
            await asyncio.get_event_loop().run_in_executor(None, self.client.ping)
            
            self.write_api = self.client.write_api(write_options=ASYNCHRONOUS)
            self.query_api = self.client.query_api()
            
            print(f"[OK] Connected to InfluxDB at {INFLUX_URL}")
            print(f"[OK] Using bucket: {self.bucket}, org: {self.org}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to connect to InfluxDB: {e}")
            return False
    
    async def test_connection(self):
        """Test InfluxDB connection and permissions asynchronously"""
        try:
            if not self.client:
                print("[ERROR] Not connected to InfluxDB")
                return False
            
            # Test write permission
            test_point = Point("connection_test").field("test", 1).time(datetime.utcnow())
            await asyncio.get_event_loop().run_in_executor(
                None, 
                lambda: self.write_api.write(bucket=self.bucket, record=test_point)
            )
            
            # Test read permission
            query = f'from(bucket: "{self.bucket}") |> range(start: -1m) |> filter(fn: (r) => r._measurement == "connection_test")'
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.query_api.query(query)
            )
            
            # Clean up test data
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.delete_api().delete(
                    start=datetime.utcnow() - timedelta(minutes=1), 
                    stop=datetime.utcnow(), 
                    predicate='_measurement="connection_test"', 
                    bucket=self.bucket
                )
            )
            
            print("[OK] InfluxDB connection test successful")
            return True
            
        except Exception as e:
            print(f"[ERROR] InfluxDB connection test failed: {e}")
            return False
    
    def get_measurement_name(self, symbol: str, year: int) -> str:
        """Generate measurement name: symbol_1m_year_historical"""
        return f"{symbol}_1m_{year}_historical"
    
    async def store_historical_data(self, symbol: str, year: int, data: List[Dict[str, Any]]) -> bool:
        """Store historical data for a symbol and year asynchronously"""
        try:
            if not data:
                print(f"[WARNING] No data to store for {symbol} year {year}")
                return False
            
            measurement = self.get_measurement_name(symbol, year)
            points = []
            
            for record in data:
                # Convert date string to datetime if needed
                if isinstance(record['date'], str):
                    date_obj = datetime.fromisoformat(record['date'].replace('Z', '+00:00'))
                else:
                    date_obj = record['date']
                
                # Create InfluxDB point
                point = Point(measurement) \
                    .tag("symbol", symbol) \
                    .tag("year", str(year)) \
                    .tag("timeframe", "1m") \
                    .field("open", float(record['open'])) \
                    .field("high", float(record['high'])) \
                    .field("low", float(record['low'])) \
                    .field("close", float(record['close'])) \
                    .field("volume", int(record['volume'])) \
                    .time(date_obj)
                
                points.append(point)
            
            # Write to InfluxDB asynchronously
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.write_api.write(bucket=self.bucket, record=points)
            )
            
            print(f"[OK] Stored {len(points)} records for {symbol} year {year} in measurement '{measurement}'")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to store data for {symbol} year {year}: {e}")
            return False
    
    async def store_historical_data_batch(self, data_batches: List[Dict[str, Any]]) -> bool:
        """Store multiple batches of historical data asynchronously"""
        try:
            if not data_batches:
                print("[WARNING] No data batches to store")
                return False
            
            # Create tasks for all batches
            tasks = []
            for batch in data_batches:
                symbol = batch['symbol']
                year = batch['year']
                data = batch['data']
                task = self.store_historical_data(symbol, year, data)
                tasks.append(task)
            
            # Execute all tasks concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Check results
            success_count = sum(1 for result in results if result is True)
            total_count = len(results)
            
            print(f"[OK] Batch storage completed: {success_count}/{total_count} successful")
            return success_count == total_count
            
        except Exception as e:
            print(f"[ERROR] Failed to store data batches: {e}")
            return False
    
    async def get_stored_years(self, symbol: str) -> List[int]:
        """Get list of years that have data stored for a symbol"""
        try:
            # Query to find all measurements for this symbol
            query = f'''
            import "influxdata/influxdb/schema"
            schema.measurements(bucket: "{self.bucket}")
            |> filter(fn: (r) => r._value =~ /^{symbol}_1m_.*_historical$/)
            '''
            
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.query_api.query(query)
            )
            years = []
            
            for table in result:
                for record in table.records:
                    measurement_name = record.get_value()
                    # Extract year from measurement name
                    parts = measurement_name.split('_')
                    if len(parts) >= 4 and parts[-2].isdigit():
                        years.append(int(parts[-2]))
            
            return sorted(years)
            
        except Exception as e:
            print(f"[ERROR] Failed to get stored years for {symbol}: {e}")
            return []
    
    async def get_data_summary(self) -> Dict[str, List[str]]:
        """Get summary of all stored data asynchronously"""
        try:
            # Query to get all measurements
            query = f'''
            import "influxdata/influxdb/schema"
            schema.measurements(bucket: "{self.bucket}")
            |> filter(fn: (r) => r._value =~ /.*_1m_.*_historical$/)
            '''
            
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.query_api.query(query)
            )
            measurements = []
            
            for table in result:
                for record in table.records:
                    measurements.append(record.get_value())
            
            # Group by symbol
            symbol_summary = {}
            for measurement in measurements:
                parts = measurement.split('_')
                if len(parts) >= 4:
                    symbol = parts[0]
                    year = parts[-2]
                    
                    if symbol not in symbol_summary:
                        symbol_summary[symbol] = []
                    symbol_summary[symbol].append(year)
            
            return symbol_summary
            
        except Exception as e:
            print(f"[ERROR] Failed to get data summary: {e}")
            return {}
    
    async def print_data_summary(self):
        """Print summary of stored data asynchronously"""
        summary = await self.get_data_summary()
        if not summary:
            print("[INFO] No historical data found in InfluxDB")
            return
        
        print("\n" + "=" * 80)
        print("INFLUXDB HISTORICAL DATA SUMMARY")
        print("=" * 80)
        
        for symbol in sorted(summary.keys()):
            years = sorted(summary[symbol])
            print(f"\n{symbol}:")
            print(f"  Years stored: {', '.join(years)}")
            print(f"  Total years: {len(years)}")
            print(f"  Measurements: {', '.join([f'{symbol}_1m_{year}_historical' for year in years])}")
        
        print("=" * 80)
    
    async def close(self):
        """Close InfluxDB connection asynchronously"""
        if self.client:
            await asyncio.get_event_loop().run_in_executor(None, self.client.close)
            print("[OK] InfluxDB connection closed")
