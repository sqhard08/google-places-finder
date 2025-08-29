# Google Places API Configuration

# Your Google Places API key
API_KEY = "YOUR_ACTUAL_API_KEY_HERE"

# API Configuration  
API_ENDPOINTS = {
    "nearby_search": "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
    "text_search": "https://maps.googleapis.com/maps/api/place/textsearch/json",
    "place_details": "https://maps.googleapis.com/maps/api/place/details/json", 
    "places_new": "https://places.googleapis.com/v1/places"
}

# Request rate limiting (seconds between requests)
REQUEST_DELAYS = {
    "between_searches": 1,     # Delay between searches by different keywords
    "between_pages": 2,        # Delay between pagination requests  
    "between_details": 0.1     # Delay between place details requests
}

# Security settings
SECURITY = {
    "use_https_only": True,
    "verify_ssl": True,
    "timeout_seconds": 30
}

# ===============================================
# SEARCH CONFIGURATION
# ===============================================

# SEARCH SETTINGS
SEARCH_RADIUS_KM = 10
CENTER_LATITUDE = 40.7128
CENTER_LONGITUDE = -74.0060
PLACE_TYPE = "restaurant"

SEARCH_KEYWORDS = [
    "New York restaurant",
    "Restaurant New York",
    "Restaurants in New York",
    "NYC restaurant",
    "Manhattan restaurant",
    "restaurant NYC",
    "best restaurants NYC",
    "top restaurants New York",
    "dining New York",
    "food New York"
]

# LOCALIZATION SETTINGS
LANGUAGE_CODE = 'en'  # API response language
REGION_CODE = 'us'    # Search region

# FILTERING SETTINGS
FILTER_BY_BUSINESS_STATUS = True  # Filter only operational businesses
REQUIRED_BUSINESS_STATUS = 'OPERATIONAL'  # Required business status

# HTTP REQUEST SETTINGS
REQUEST_TIMEOUT = 5  # HTTP request timeout (seconds)
RETRY_DELAY = 2      # Delay for retry requests (seconds)
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

# Search modes
USE_KEYWORD_SEARCH = True  # Use keyword-based search
USE_NEARBY_SEARCH = True   # Use nearby search

# Pagination settings  
USE_PAGINATION = True      # Enable pagination to get up to 60 results