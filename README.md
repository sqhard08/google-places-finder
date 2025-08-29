# Google Places Finder

Python script that discovers and catalogs businesses using Google Places API. Combines keyword search and location-based discovery to provide comprehensive business data for market research and analysis.

## What This Script Does

**Google Places Finder** performs intelligent business discovery by:

1. **Searching with Keywords**: Uses your custom search terms (like "restaurant downtown" or "coffee shop") to find businesses through Google's Text Search API
2. **Location-Based Discovery**: Searches for specific business types (restaurant, hotel, etc.) within your defined radius using Nearby Search API
3. **Smart Deduplication**: Automatically removes duplicate results using unique place IDs
4. **Data Enhancement**: Enriches each business with detailed information including:
   - Contact details (phone, website, address)
   - Business hours and operational status
   - Customer ratings and review counts
   - Menu links (for restaurants/cafes)
   - Localized business categories
5. **Professional Export**: Saves results in Excel format for business analysis and JSON for data integration

## Features

- **Dual Search Strategy**: Combines keyword-based Text Search and location-based Nearby Search for maximum business discovery
- **Advanced Pagination**: Retrieves up to 60 results per search query (3 pages × 20 results each)
- **Rich Console Output**: Colored progress tracking with timestamps and error reporting
- **Type Safety**: Modern Python 3.12+ with full Pydantic validation for API responses
- **Multi-format Export**: Professional Excel spreadsheets and JSON files with complete data
- **Business Intelligence**: Ratings, contact info, operating hours, and menu discovery
- **Multi-language Support**: Configurable response language and regional settings

## Requirements

- Python 3.9+ (3.12+ recommended)
- Google Places API key with enabled services:
  - Places API (New)
  - Places API (Legacy - Nearby Search)
  - Places API (Legacy - Text Search)

## Download and Setup

### Download from GitHub
```bash
# Clone the repository
git clone https://github.com/sqhard08/google-places-finder.git

# Navigate to project folder
cd google-places-finder
```

### Quick Setup
1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup configuration:**
   ```bash
   cp config.example.py config.py
   ```
   Edit `config.py` and add your Google Places API key

3. **Run the script:**
   ```bash
   python places_finder.py
   ```

### Required Changes in config.py
```python
# Your Google Places API key
API_KEY = "your-actual-api-key-here"

# Search center coordinates (your target city)
CENTER_LATITUDE = 40.7128   # Latitude
CENTER_LONGITUDE = -74.0060 # Longitude

# Search parameters
SEARCH_RADIUS_KM = 10
PLACE_TYPE = "restaurant"  # restaurant, bar, cafe, hotel, etc.
```

## Step-by-Step Setup Guide

### 1. Get Google Places API Key

1. Visit [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - **Places API (New)** - for enhanced business data
   - **Places API (Legacy)** - for Nearby Search and Text Search
4. Create credentials (API Key)
5. Optionally restrict the API key to your IP address for security

### 2. Create Configuration File

Create your `config.py` from the template:

```bash
cp config.example.py config.py
```

Edit the key parameters:
```python
# Google Places API Configuration
API_KEY = "YOUR_ACTUAL_API_KEY_HERE"

# Search Configuration
SEARCH_RADIUS_KM = 10
CENTER_LATITUDE = 40.7128   # New York City example
CENTER_LONGITUDE = -74.0060
PLACE_TYPE = "restaurant"

# Custom search keywords for enhanced discovery
SEARCH_KEYWORDS = [
    "restaurant New York",
    "restaurants NYC",
    "dining Manhattan"
]

# Language and Region Settings
LANGUAGE_CODE = 'en'
REGION_CODE = 'us' 
```

## Detailed Configuration Explanation

### Search Area Settings
```python
# Define your search center and radius
CENTER_LATITUDE = 40.7128    # Latitude of search center
CENTER_LONGITUDE = -74.0060  # Longitude of search center  
SEARCH_RADIUS_KM = 10        # Search radius in kilometers (max 50km)
```

### Business Type Selection
```python
PLACE_TYPE = "restaurant"  # Choose from supported types below
```

**Supported business types:**
- **Food & Dining**: `restaurant`, `cafe`, `bar`, `bakery`, `meal_delivery`, `meal_takeaway`
- **Accommodation**: `lodging`, `hotel`, `motel`, `resort`
- **Shopping**: `store`, `shopping_mall`, `supermarket`, `convenience_store`
- **Services**: `gas_station`, `bank`, `atm`, `hospital`, `pharmacy`, `gym`
- **Entertainment**: `tourist_attraction`, `amusement_park`, `night_club`, `casino`

### Search Keywords Configuration
```python
# Customize keywords for your specific needs
SEARCH_KEYWORDS = [
    "restaurant downtown",      # Location-specific
    "fine dining",             # Category-specific  
    "Italian restaurant",      # Cuisine-specific
    "restaurant near me"       # General discovery
]
```

### Language and Localization
```python
LANGUAGE_CODE = 'en'  # API response language
REGION_CODE = 'us'    # Influences search results and formatting
```

**Common language/region combinations:**
- English US: `LANGUAGE_CODE = 'en'`, `REGION_CODE = 'us'`
- Ukrainian: `LANGUAGE_CODE = 'uk'`, `REGION_CODE = 'ua'`
- German: `LANGUAGE_CODE = 'de'`, `REGION_CODE = 'de'`

### Search Mode Options
```python
USE_KEYWORD_SEARCH = True   # Search using your custom keywords
USE_NEARBY_SEARCH = True    # Search by business type in radius
USE_PAGINATION = True       # Get maximum results (60 vs 20)
```

### Business Status Filtering
```python
FILTER_BY_BUSINESS_STATUS = True          # Enable status filtering
REQUIRED_BUSINESS_STATUS = 'OPERATIONAL'  # Only active businesses
```

## Usage Examples

### Restaurant Research in New York
```python
CENTER_LATITUDE = 40.7128
CENTER_LONGITUDE = -74.0060
PLACE_TYPE = "restaurant"
SEARCH_KEYWORDS = ["restaurant Manhattan", "fine dining NYC"]
```

### Hotel Discovery in Berlin
```python
CENTER_LATITUDE = 52.5200
CENTER_LONGITUDE = 13.4050
PLACE_TYPE = "lodging"
SEARCH_KEYWORDS = ["hotel Berlin", "business hotel"]
LANGUAGE_CODE = 'de'
REGION_CODE = 'de'
```

## What You Get

The script generates comprehensive business data in two formats:

### Excel File: `places_{type}_{radius}km_keywords.xlsx`
Professional spreadsheet with columns:
- Business name and address
- Google Maps link for easy access
- Ratings and review counts
- Contact information (phone, website)
- Operating hours (full weekly schedule)
- Business category and type
- Operational status

### JSON File: `places_{type}_{radius}km_keywords.json`
Complete technical data including:
- Full API response data
- Search parameters for reproducibility  
- Geocoordinates and place IDs
- Raw business attributes

## Script Output During Execution

The script provides real-time progress tracking:

```
================================================================================
UNIVERSAL BUSINESS FINDER
================================================================================
📍 Search Center: 40.7128, -74.0060
📏 Search Radius: 10 km
🏷️ Business Type: restaurant
📝 Keyword Search: ON
🌍 Nearby Search: ON
🔄 Pagination: ON (up to 60 results per query)
--------------------------------------------------------------------------------

🔍 Keyword Search...
   📝 Keyword 1/3: 'restaurant Manhattan'
      ✅ Found 20 places, added 18 unique restaurants
   📝 Keyword 2/3: 'fine dining NYC'  
      ✅ Found 20 places, added 12 unique restaurants

🌍 Nearby Search by Type...
   ✅ Found 20 places, added 15 new restaurants

✅ Total unique businesses found: 45

📋 Getting detailed information for 45 places...
   1/45 The French Laundry... ✅
   2/45 Le Bernardin... ✅

📊 Excel file saved: 'places_restaurant_10km_keywords.xlsx'
💾 JSON file saved: 'places_restaurant_10km_keywords.json'

✅ Search completed! Found 45 unique restaurants.
```

## Advanced Configuration Options

### Search Strategy Settings
```python
# config.py - Primary search parameters
PLACE_TYPE = "restaurant"           # Target business type
RADIUS = 10000                      # 10km search radius (max: 50000)
LATITUDE = 40.7128                  # Target location coordinates
LONGITUDE = -74.0060

# Search enhancement toggles
USE_KEYWORD_SEARCH = True           # Use keyword-based queries
USE_NEARBY_SEARCH = True            # Use Google's nearby search
USE_PAGINATION = True               # Get multiple pages of results
```

### Performance Optimization
```python
# For large searches (>100 expected results):
USE_CACHE = True                    # Cache API responses
DELAY_BETWEEN_REQUESTS = 0.1        # Rate limiting (seconds)

# For quick searches:
USE_KEYWORD_SEARCH = False          # Nearby search only
USE_PAGINATION = False              # First page only
```