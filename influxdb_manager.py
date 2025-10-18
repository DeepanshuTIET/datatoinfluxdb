"""
InfluxDB Data Manager
Utility script to query, manage, and analyze data stored in InfluxDB
"""

from datetime import datetime, timedelta
from influxdb_storage import InfluxDBStorage
from config import INFLUX_URL, INFLUX_TOKEN, INFLUX_ORG, INFLUX_BUCKET

class InfluxDBManager:
    def __init__(self):
        """Initialize InfluxDB manager"""
        self.influxdb = InfluxDBStorage()
    
    def connect(self):
        """Connect to InfluxDB"""
        return self.influxdb.connect()
    
    def list_all_measurements(self):
        """List all measurements in the bucket"""
        try:
            query = f'''
            import "influxdata/influxdb/schema"
            schema.measurements(bucket: "{INFLUX_BUCKET}")
            |> filter(fn: (r) => r._value =~ /.*_1m_.*_historical$/)
            |> sort()
            '''
            
            result = self.influxdb.query_api.query(query)
            measurements = []
            
            for table in result:
                for record in table.records:
                    measurements.append(record.get_value())
            
            return measurements
            
        except Exception as e:
            print(f"[ERROR] Failed to list measurements: {e}")
            return []
    
    def get_symbol_data_summary(self, symbol):
        """Get detailed summary for a specific symbol"""
        try:
            # Get all measurements for this symbol
            query = f'''
            import "influxdata/influxdb/schema"
            schema.measurements(bucket: "{INFLUX_BUCKET}")
            |> filter(fn: (r) => r._value =~ /^{symbol}_1m_.*_historical$/)
            '''
            
            result = self.influxdb.query_api.query(query)
            measurements = []
            
            for table in result:
                for record in table.records:
                    measurements.append(record.get_value())
            
            if not measurements:
                return None
            
            # Get record counts for each measurement
            summary = {}
            for measurement in measurements:
                count_query = f'''
                from(bucket: "{INFLUX_BUCKET}")
                |> range(start: 0)
                |> filter(fn: (r) => r._measurement == "{measurement}")
                |> count()
                '''
                
                count_result = self.influxdb.query_api.query(count_query)
                record_count = 0
                
                for table in count_result:
                    for record in table.records:
                        record_count = record.get_value()
                        break
                
                # Extract year from measurement name
                parts = measurement.split('_')
                year = parts[-2] if len(parts) >= 4 else "unknown"
                
                summary[year] = {
                    'measurement': measurement,
                    'records': record_count
                }
            
            return summary
            
        except Exception as e:
            print(f"[ERROR] Failed to get symbol summary for {symbol}: {e}")
            return None
    
    def get_data_range(self, symbol, year):
        """Get date range for a specific symbol and year"""
        try:
            measurement = f"{symbol}_1m_{year}_historical"
            
            query = f'''
            from(bucket: "{INFLUX_BUCKET}")
            |> range(start: 0)
            |> filter(fn: (r) => r._measurement == "{measurement}")
            |> filter(fn: (r) => r._field == "close")
            |> first()
            '''
            
            first_result = self.influxdb.query_api.query(query)
            first_date = None
            
            for table in first_result:
                for record in table.records:
                    first_date = record.get_time()
                    break
            
            query = f'''
            from(bucket: "{INFLUX_BUCKET}")
            |> range(start: 0)
            |> filter(fn: (r) => r._measurement == "{measurement}")
            |> filter(fn: (r) => r._field == "close")
            |> last()
            '''
            
            last_result = self.influxdb.query_api.query(query)
            last_date = None
            
            for table in last_result:
                for record in table.records:
                    last_date = record.get_time()
                    break
            
            return first_date, last_date
            
        except Exception as e:
            print(f"[ERROR] Failed to get data range for {symbol} {year}: {e}")
            return None, None
    
    def print_detailed_summary(self):
        """Print detailed summary of all stored data"""
        print("\n" + "=" * 100)
        print("DETAILED INFLUXDB DATA SUMMARY")
        print("=" * 100)
        
        # Get overall summary
        overall_summary = self.influxdb.get_data_summary()
        
        if not overall_summary:
            print("[INFO] No historical data found in InfluxDB")
            return
        
        total_symbols = len(overall_summary)
        total_measurements = sum(len(years) for years in overall_summary.values())
        
        print(f"Total Symbols: {total_symbols}")
        print(f"Total Measurements: {total_measurements}")
        print()
        
        for symbol in sorted(overall_summary.keys()):
            print(f"\n{symbol.upper()}:")
            print("-" * 50)
            
            symbol_summary = self.get_symbol_data_summary(symbol)
            if symbol_summary:
                total_records = 0
                for year in sorted(symbol_summary.keys()):
                    data = symbol_summary[year]
                    records = data['records']
                    total_records += records
                    
                    # Get date range
                    first_date, last_date = self.get_data_range(symbol, year)
                    date_range = f"{first_date.date() if first_date else 'N/A'} to {last_date.date() if last_date else 'N/A'}"
                    
                    print(f"  {year}: {records:,} records ({date_range})")
                
                print(f"  TOTAL: {total_records:,} records")
            else:
                print("  No detailed data available")
        
        print("=" * 100)
    
    def query_sample_data(self, symbol, year, limit=10):
        """Query sample data for a symbol and year showing all fields"""
        try:
            measurement = f"{symbol}_1m_{year}_historical"
            
            # Query all fields for the measurement
            query = f'''
            from(bucket: "{INFLUX_BUCKET}")
            |> range(start: 0)
            |> filter(fn: (r) => r._measurement == "{measurement}")
            |> limit(n: {limit})
            |> sort(columns: ["_time"])
            '''
            
            result = self.influxdb.query_api.query(query)
            
            print(f"\nSample data for {symbol} {year} (first {limit} records):")
            print("-" * 100)
            print(f"{'Time':<20} {'Open':<10} {'High':<10} {'Low':<10} {'Close':<10} {'Volume':<10}")
            print("-" * 100)
            
            # Group records by timestamp to show all fields together
            records_by_time = {}
            for table in result:
                for record in table.records:
                    time_key = record.get_time()
                    if time_key not in records_by_time:
                        records_by_time[time_key] = {}
                    records_by_time[time_key][record.get_field()] = record.get_value()
            
            # Display grouped records
            for time_key in sorted(records_by_time.keys())[:limit]:
                time_str = time_key.strftime("%Y-%m-%d %H:%M:%S")
                data = records_by_time[time_key]
                open_price = data.get('open', 0)
                high_price = data.get('high', 0)
                low_price = data.get('low', 0)
                close_price = data.get('close', 0)
                volume = data.get('volume', 0)
                
                print(f"{time_str:<20} {open_price:<10.2f} {high_price:<10.2f} {low_price:<10.2f} {close_price:<10.2f} {volume:<10.0f}")
            
            print("-" * 100)
            
        except Exception as e:
            print(f"[ERROR] Failed to query sample data for {symbol} {year}: {e}")
    
    def verify_all_fields(self, symbol, year):
        """Verify that all fields (open, high, low, close, volume) are stored"""
        try:
            measurement = f"{symbol}_1m_{year}_historical"
            
            # Query to get all unique fields for this measurement
            query = f'''
            from(bucket: "{INFLUX_BUCKET}")
            |> range(start: 0)
            |> filter(fn: (r) => r._measurement == "{measurement}")
            |> keep(columns: ["_field"])
            |> distinct(column: "_field")
            '''
            
            result = self.influxdb.query_api.query(query)
            fields = []
            
            for table in result:
                for record in table.records:
                    fields.append(record.get_value())
            
            print(f"\nFields stored for {symbol} {year}:")
            print("-" * 40)
            for field in sorted(fields):
                print(f"  ✓ {field}")
            
            expected_fields = ['open', 'high', 'low', 'close', 'volume']
            missing_fields = [f for f in expected_fields if f not in fields]
            
            if missing_fields:
                print(f"\n⚠️  Missing fields: {missing_fields}")
            else:
                print(f"\n✅ All expected fields are present!")
            
            print("-" * 40)
            
        except Exception as e:
            print(f"[ERROR] Failed to verify fields for {symbol} {year}: {e}")

def main():
    """Main function for InfluxDB management"""
    print("=" * 80)
    print("InfluxDB Data Manager")
    print("=" * 80)
    
    manager = InfluxDBManager()
    
    if not manager.connect():
        print("[ERROR] Failed to connect to InfluxDB")
        return
    
    while True:
        print("\nOptions:")
        print("1. List all measurements")
        print("2. Print detailed summary")
        print("3. Get symbol summary")
        print("4. Query sample data")
        print("5. Verify all fields for symbol/year")
        print("6. Exit")
        
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == "1":
            measurements = manager.list_all_measurements()
            if measurements:
                print(f"\nFound {len(measurements)} measurements:")
                for measurement in measurements:
                    print(f"  - {measurement}")
            else:
                print("\nNo measurements found")
        
        elif choice == "2":
            manager.print_detailed_summary()
        
        elif choice == "3":
            symbol = input("Enter symbol: ").strip().upper()
            summary = manager.get_symbol_data_summary(symbol)
            if summary:
                print(f"\n{symbol} Summary:")
                for year in sorted(summary.keys()):
                    data = summary[year]
                    print(f"  {year}: {data['records']:,} records")
            else:
                print(f"\nNo data found for {symbol}")
        
        elif choice == "4":
            symbol = input("Enter symbol: ").strip().upper()
            year = input("Enter year: ").strip()
            try:
                year = int(year)
                manager.query_sample_data(symbol, year)
            except ValueError:
                print("Invalid year")
        
        elif choice == "5":
            symbol = input("Enter symbol: ").strip().upper()
            year = input("Enter year: ").strip()
            try:
                year = int(year)
                manager.verify_all_fields(symbol, year)
            except ValueError:
                print("Invalid year")
        
        elif choice == "6":
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice")

if __name__ == "__main__":
    main()

