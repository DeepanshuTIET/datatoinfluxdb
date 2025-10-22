# 📈 Kite Connect to InfluxDB Data Fetcher

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![InfluxDB 2.0+](https://img.shields.io/badge/InfluxDB-2.0+-orange.svg)](https://www.influxdata.com/)

A comprehensive system to fetch 1-minute historical stock data from Kite Connect and store it directly into InfluxDB with proper measurement naming and data structure.

> **🚀 Now with Multithreading & Async Support!** Process multiple stocks in parallel for maximum performance.

## 🚀 Features

- **Direct InfluxDB Storage**: No CSV files, data goes straight to InfluxDB
- **Multithreaded Processing**: Fetch and store multiple stocks in parallel
- **Immediate Storage**: Data is stored as soon as it's fetched (no waiting for all stocks)
- **Proper Measurement Naming**: `symbol_1m_year_historical` format
- **Last 5 Years Data**: Fetches data for the last 5 years (6 measurements per symbol)
- **Smart Caching**: Skips already stored years to avoid duplicate data
- **Connection Testing**: Validates InfluxDB connection before starting
- **Data Management**: Tools to query, verify, and manage stored data
- **All OHLCV Fields**: Stores open, high, low, close, and volume data
- **Rate Limiting**: Respects API limits with proper delays

## 📋 Prerequisites

- Python 3.8+
- InfluxDB 2.0+ running locally or remotely
- Kite Connect API credentials
- Active internet connection

## ⚡ Quick Start

```bash
# Clone the repository
git clone https://github.com/your-username/datatoinfluxdb.git
cd datatoinfluxdb

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .sample.env .env
# Edit .env with your credentials

# Authenticate with Kite Connect
python auth.py

# Add your stock symbols to stocks.txt
echo "RELIANCE" >> stocks.txt

# Fetch data (multithreaded version recommended)
python fetch_to_influxdb_threaded.py
```

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/datatoinfluxdb.git
cd datatoinfluxdb
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy the sample environment file and fill in your credentials:
```bash
cp .sample.env .env
```

Edit `.env` with your actual values:
```env
# Kite Connect API Credentials
API_KEY = "your_api_key"
API_SECRET = "your_api_secret"
CLIENT_ID = "your_client_id"
PASSWORD = "your_password"
TWO_FA = "your_2fa"

# InfluxDB Configuration
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "your_influx_token"
INFLUX_ORG = "kite_org"
INFLUX_BUCKET = "kite_data"

# Grafana Configuration (Optional)
GRAFANA_URL = "http://localhost:3000"
GRAFANA_USERNAME = "admin"
GRAFANA_PASSWORD = "admin123"
```

### 4. Setup InfluxDB
Make sure InfluxDB is running and you have:
- A bucket named `kite_data` (or update the bucket name in `.env`)
- An organization named `kite_org` (or update the org name in `.env`)
- A token with read/write permissions

### 5. Setup Kite Connect
1. Run `python auth.py` to authenticate with Kite Connect
2. Add your stock symbols to `stocks.txt` (one per line)

## 🚀 Usage

### Fetch Data to InfluxDB

**Multithreaded Version (⭐ RECOMMENDED):**
```bash
python fetch_to_influxdb_threaded.py
```

**Async Version:**
```bash
python fetch_to_influxdb_async.py
```

**Standard Version (Sequential):**
```bash
python fetch_to_influxdb.py
```

All versions will:
- Connect to both Kite Connect and InfluxDB
- Fetch 1-minute historical data for the last 5 years
- Store data in InfluxDB with measurements like:
  - `RELIANCE_1m_2020_historical`
  - `RELIANCE_1m_2021_historical`
  - `RELIANCE_1m_2022_historical`
  - `RELIANCE_1m_2023_historical`
  - `RELIANCE_1m_2024_historical`
  - `RELIANCE_1m_2025_historical`

**Multithreaded Benefits (fetch_to_influxdb_threaded.py):**
- ⚡ **Parallel execution**: Multiple stocks fetched simultaneously
- 💾 **Immediate storage**: Each stock is stored as soon as it's fetched
- 🚀 **Maximum performance**: Fastest option for multiple stocks
- 📊 **Real-time progress**: See results as each stock completes
- ⚙️ **Configurable threads**: Choose 3-10 concurrent threads
- 🎯 **Thread-safe**: Properly synchronized operations

**Async Benefits (fetch_to_influxdb_async.py):**
- Concurrent data processing for multiple stocks
- Better performance with large datasets
- Non-blocking I/O operations
- Faster overall execution time

**Standard Benefits (fetch_to_influxdb.py):**
- Simple and straightforward
- Lower memory usage
- Easier to debug
- Good for single stock or small datasets

### Manage InfluxDB Data
```bash
python influxdb_manager.py
```

This provides options to:
- List all measurements
- View detailed data summary
- Get symbol-specific summaries
- Query sample data with all fields
- Verify all fields for a symbol/year

### Check Specific Stock Data
```bash
python check_hdfc_data.py  # For HDFC specifically
```

## 📊 Data Structure

### Measurement Format
- **Name**: `{SYMBOL}_1m_{YEAR}_historical`
- **Tags**: 
  - `symbol`: Stock symbol (e.g., "RELIANCE")
  - `year`: Year (e.g., "2024")
  - `timeframe`: Always "1m"
- **Fields**:
  - `open`: Opening price
  - `high`: High price
  - `low`: Low price
  - `close`: Closing price
  - `volume`: Trading volume
- **Timestamp**: 1-minute intervals

### Example Data Structure
```
Measurement: RELIANCE_1m_2024_historical
Tags: symbol=RELIANCE, year=2024, timeframe=1m
Fields: open=2500.00, high=2510.00, low=2495.00, close=2505.00, volume=1000
Time: 2024-01-01T09:15:00Z
```

## 📁 Project Files

| File | Description |
|------|-------------|
| `fetch_to_influxdb_threaded.py` | **⭐ Multithreaded data fetcher (RECOMMENDED)** |
| `fetch_to_influxdb_async.py` | Async data fetcher |
| `fetch_to_influxdb.py` | Standard sequential data fetcher |
| `influxdb_storage.py` | InfluxDB storage class |
| `influxdb_storage_async.py` | Async InfluxDB storage class |
| `influxdb_manager.py` | Data management utility |
| `config.py` | Environment variable loader |
| `auth.py` | Kite Connect authentication |
| `stocks.txt` | List of stock symbols to fetch |
| `requirements.txt` | Python dependencies |
| `.sample.env` | Environment variables template |
| `docker-compose.yml` | Docker setup for InfluxDB |
| `README.md` | This file - project documentation |
| `TROUBLESHOOTING.md` | **Detailed troubleshooting guide** |
| `CONTRIBUTING.md` | Contribution guidelines |

## 🔍 Example Queries

### Get all data for RELIANCE in 2024:
```flux
from(bucket: "kite_data")
  |> range(start: 2024-01-01, stop: 2024-12-31)
  |> filter(fn: (r) => r._measurement == "RELIANCE_1m_2024_historical")
  |> filter(fn: (r) => r._field == "close")
```

### Get all measurements for a symbol:
```flux
import "influxdata/influxdb/schema"
schema.measurements(bucket: "kite_data")
  |> filter(fn: (r) => r._value =~ /^RELIANCE_1m_.*_historical$/)
```

### Get OHLCV data for a specific time range:
```flux
from(bucket: "kite_data")
  |> range(start: 2024-01-01T09:00:00Z, stop: 2024-01-01T16:00:00Z)
  |> filter(fn: (r) => r._measurement == "RELIANCE_1m_2024_historical")
  |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
```

## 🐳 Docker Setup

If you want to run InfluxDB using Docker:

```bash
docker-compose up -d
```

This will start:
- InfluxDB on `http://localhost:8086`
- Grafana on `http://localhost:3000` (admin/admin123)

## 🔧 Troubleshooting

### Quick Fixes for Common Errors

**❌ "bucket 'kite_data' not found"**
- Solution: Create the bucket in InfluxDB UI or update your `.env` file with an existing bucket name
- See [TROUBLESHOOTING.md](TROUBLESHOOTING.md#1--bucket-not-found-error) for detailed steps

**❌ Connection Aborted Error (10053)**
- Solution: Use fewer threads (2-3 instead of 5+)
- The updated script now includes batch writing and retry logic
- See [TROUBLESHOOTING.md](TROUBLESHOOTING.md#2--connection-aborted-error-10053) for more info

**❌ Too many concurrent threads causing issues**
- Solution: Start with 2-3 threads, especially for first-time data fetch
- Monitor system resources

**📖 For detailed troubleshooting, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)**

### Common Issues

1. **Authentication Failed**
   - Run `python auth.py` first
   - Check your API credentials in `.env`

2. **InfluxDB Connection Failed**
   - Verify InfluxDB is running at `http://localhost:8086`
   - Check your token and organization settings
   - **Ensure the bucket exists** (see [TROUBLESHOOTING.md](TROUBLESHOOTING.md))

3. **No Data Stored**
   - Check if stocks are listed in `stocks.txt`
   - Verify the stock symbols are valid NSE symbols
   - Check API rate limits

4. **Connection Errors with Multithreading**
   - Reduce number of concurrent threads (use 2-3)
   - Check InfluxDB resource limits
   - See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for solutions

### Data Verification

To verify your data is stored correctly:
```bash
python influxdb_manager.py
# Choose option 5: "Verify all fields for symbol/year"
```

## 📈 Data Management

### Viewing Data
- Use InfluxDB UI at `http://localhost:8086`
- Use Grafana at `http://localhost:3000`
- Use the included `influxdb_manager.py` script

### Data Summary
The system provides detailed summaries showing:
- Total symbols stored
- Years available for each symbol
- Record counts per year
- Date ranges for each year

## ⚡ Performance Notes

- **Multithreaded version**: Can process 5-10 stocks simultaneously (configurable)
- **Typical speedup**: 3-8x faster than sequential processing
- Data is fetched in 30-day chunks to respect API limits
- Rate limiting: 0.1 second delay between requests
- Smart caching: Skips already stored years
- Each symbol creates up to 6 measurements (last 5 years + current year)
- **Immediate storage**: Data is written to InfluxDB as soon as it's fetched
- **Thread-safe operations**: All InfluxDB operations are properly synchronized

## 🔒 Security

- Never commit `.env` file to version control
- Keep your API credentials secure
- Use environment variables for production deployments
- Regularly rotate your InfluxDB tokens

## 📝 License

This project is for educational and personal use. Please respect Kite Connect's API terms of service.

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

### Ways to Contribute
- 🐛 Report bugs
- 💡 Suggest new features
- 📝 Improve documentation
- 🚀 Submit pull requests
- ⭐ Star the repository

## 📞 Support

If you encounter any issues:
1. Check the troubleshooting section
2. Verify your configuration
3. Check the logs for error messages
4. Ensure all dependencies are installed correctly
5. Open an issue on GitHub

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Kite Connect](https://kite.trade/) for the API
- [InfluxDB](https://www.influxdata.com/) for time-series database
- [Python Community](https://www.python.org/community/) for excellent libraries
