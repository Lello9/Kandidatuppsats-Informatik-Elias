"""
SMHI weather station configuration for different energy companies.
Provides station IDs and metadata for temperature data retrieval.
"""

from pathlib import Path
from src.core.base_preprocessor.aim_config import (
    ELECTRICITY_DIR, HEAT_DIR,
    ST_DIR, SK_DIR, KG_DIR, NB_DIR, HG_DIR, KN_DIR, EN_DIR, BE_DIR
)

# Dictionary of SMHI weather stations for all energy companies
# Each company has primary and fallback station IDs
SMHI_STATIONS = {
    HEAT_DIR: {
        ST_DIR: {
            "primary_station": "97120",
            "fallback_station": "98210",  # Stockholm as fallback
            "location": "Södertälje",
            "active": True,
            "latitude": 59.2141,
            "longitude": 17.6291
        },
        BE_DIR: {
            "primary_station": "72450",  # Borås station (corrected from Borlänge)
            "fallback_station": "72420",  # Nearby Gothenburg as fallback
            "location": "Borås",
            "active": True,
            "latitude": 57.7607, 
            "longitude": 12.9468
        },
        HG_DIR: {
            "primary_station": "62160",
            "fallback_station": "62140",  # Nyhamnsläge as fallback
            "location": "Höganäs",
            "active": False,  # Inactive after 1962
            "latitude": 56.1917,
            "longitude": 12.6014
        },
        KG_DIR: {
            "primary_station": "94200",
            "fallback_station": "94170",  # Villingsberg as fallback
            "location": "Karlskoga",
            "active": False,  # Historical data only
            "latitude": 59.3271,
            "longitude": 14.5191
        }
    },
    ELECTRICITY_DIR: {
        SK_DIR: {
            "primary_station": "83230",
            "fallback_station": "83630",  # Rånna as nearby active station
            "location": "Skövde",
            "active": True,
            "latitude": 58.3943,
            "longitude": 13.8406
        },
        NB_DIR: {
            "primary_station": "82110",
            "fallback_station": "16036",  # Lekåsa as fallback
            "location": "Gendalen (near Nossebro)",
            "active": False,  # Will be inactive after 2025
            "end_date": "2025-04-01",
            "latitude": 58.1582,
            "longitude": 12.6448
        },
        KN_DIR: {
            "primary_station": "64130",
            "fallback_station": "64131",  # Karlshamn sockerbruk as nearby active station
            "location": "Karlshamn",
            "active": True,
            "latitude": 56.1820,
            "longitude": 14.8494
        },
        EN_DIR: {
            # No specific data provided for EN
            "primary_station": "98210",  # Stockholm as default
            "fallback_station": "97120",  # Södertälje as fallback
            "location": "Stockholm (default)",
            "active": True,
            "latitude": 59.3293,
            "longitude": 18.0686
        }
    }
}

# Default fallback station (Stockholm)
DEFAULT_STATION = "98210"

def get_station_ids(energy_type, company):
    """
    Get the primary and fallback station IDs for a specific company.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code (st, sk, etc.)
    
    Returns:
        tuple: (primary_station_id, fallback_station_id)
    """
    try:
        company_config = SMHI_STATIONS.get(energy_type, {}).get(company, None)
        
        if company_config:
            primary = company_config.get("primary_station")
            fallback = company_config.get("fallback_station")
            
            # If primary is None or company is inactive, use fallback as primary
            if not primary or not company_config.get("active", False):
                return fallback, DEFAULT_STATION
                
            return primary, fallback
        
        # If company not found, return default Stockholm station
        return DEFAULT_STATION, None
        
    except Exception as e:
        print(f"Error retrieving station IDs: {e}")
        return DEFAULT_STATION, None

def is_station_active(energy_type, company):
    """
    Check if the primary station for a company is still active.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code
    
    Returns:
        bool: True if active, False otherwise
    """
    company_config = SMHI_STATIONS.get(energy_type, {}).get(company, {})
    return company_config.get("active", False)

def get_station_metadata(energy_type, company):
    """
    Get full metadata for a company's weather station.
    
    Args:
        energy_type: Energy type (heat or electricity)
        company: Company code
    
    Returns:
        dict: Station metadata or None if not found
    """
    return SMHI_STATIONS.get(energy_type, {}).get(company, None)