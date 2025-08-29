#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import pandas as pd
import json
import time
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Union, Literal
from html import unescape
from urllib.parse import urljoin, urlparse
from pydantic import BaseModel, Field, ValidationError
from rich.console import Console

console = Console()

try:
    from config import (
        API_KEY, API_ENDPOINTS, REQUEST_DELAYS, SECURITY,
        SEARCH_RADIUS_KM, CENTER_LATITUDE, CENTER_LONGITUDE, PLACE_TYPE,
        SEARCH_KEYWORDS, LANGUAGE_CODE, REGION_CODE,
        FILTER_BY_BUSINESS_STATUS, REQUIRED_BUSINESS_STATUS,
        REQUEST_TIMEOUT, RETRY_DELAY, USER_AGENT,
        USE_KEYWORD_SEARCH, USE_NEARBY_SEARCH, USE_PAGINATION
    )
    console.log("✅ Конфигурация загружена из config.py")
except ImportError:
    console.log("❌ Файл config.py не найден!", style="red")
    console.log("📋 Скопируйте config.example.py в config.py и добавьте ваш API ключ")
    exit(1)

if not API_KEY or API_KEY == "YOUR_ACTUAL_API_KEY_HERE":
    console.log("❌ API ключ не настроен!", style="red")
    console.log("📝 Отредактируйте config.py и добавьте ваш Google Places API ключ")
    exit(1)

# Pydantic модели для валидации API ответов
class Location(BaseModel):
    """Модель для координат места"""
    lat: float
    lng: float

class PrimaryTypeDisplayName(BaseModel):
    """Модель для отображаемого названия основного типа"""
    text: str = ""
    language_code: Optional[str] = None

class PlaceGeometry(BaseModel):
    """Модель для геометрии места"""
    location: Location

class PlacePhoto(BaseModel):
    """Модель для фотографии места"""
    height: int
    width: int
    photo_reference: str
    html_attributions: List[str] = []

class OpeningHours(BaseModel):
    """Модель для часов работы"""
    open_now: Optional[bool] = None
    periods: Optional[List[Dict[str, Any]]] = None
    weekday_text: Optional[List[str]] = None

class Place(BaseModel):
    """Основная модель места из Google Places API"""
    place_id: str
    name: str
    business_status: Optional[Literal["OPERATIONAL", "CLOSED_TEMPORARILY", "CLOSED_PERMANENTLY"]] = None
    formatted_address: Optional[str] = None
    geometry: PlaceGeometry
    types: List[str] = []
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    price_level: Optional[int] = None
    photos: Optional[List[PlacePhoto]] = None
    opening_hours: Optional[OpeningHours] = None
    website: Optional[str] = None
    formatted_phone_number: Optional[str] = None
    international_phone_number: Optional[str] = None
    vicinity: Optional[str] = None
    plus_code: Optional[Dict[str, str]] = None

class PlacesApiResponse(BaseModel):
    """Модель для ответа Google Places API"""
    status: Literal["OK", "ZERO_RESULTS", "OVER_QUERY_LIMIT", "REQUEST_DENIED", "INVALID_REQUEST"]
    results: List[Place] = []
    next_page_token: Optional[str] = None
    error_message: Optional[str] = None

class PlaceDetailsResponse(BaseModel):
    """Модель для детальной информации о месте"""
    status: Literal["OK", "NOT_FOUND", "ZERO_RESULTS", "OVER_QUERY_LIMIT", "REQUEST_DENIED", "INVALID_REQUEST"]
    result: Optional[Place] = None
    error_message: Optional[str] = None

class NewApiResponse(BaseModel):
    """Модель для ответа нового Places API"""
    primaryTypeDisplayName: Optional[PrimaryTypeDisplayName] = None

# Настройки пагинации  
PAGE_DELAY = REQUEST_DELAYS.get("between_pages", 2)

def get_primary_type_display_name(place_id: str, api_key: str) -> str:
    """Получает primaryTypeDisplayName через новое Places API"""
    if not place_id:
        return ""
    
    new_api_url = API_ENDPOINTS.get("places_new", "https://places.googleapis.com/v1/places") + f"/{place_id}"
    
    headers = {
        'Content-Type': 'application/json',
        'X-Goog-Api-Key': api_key,
        'X-Goog-FieldMask': 'primaryTypeDisplayName'
    }
    
    params = {
        'languageCode': LANGUAGE_CODE,
        'regionCode': REGION_CODE
    }
    
    try:
        response = requests.get(new_api_url, headers=headers, params=params)
        
        if response.status_code == 200:
            # Валидация ответа с помощью Pydantic
            try:
                validated_data = NewApiResponse.model_validate(response.json())
                if validated_data.primaryTypeDisplayName:
                    display_name = validated_data.primaryTypeDisplayName.text
                    if display_name:
                        console.print(f" [✅]", end="", style="green")
                    return display_name
                return ""
            except ValidationError as e:
                console.log(f"Ошибка валидации ответа New API: {e}", style="yellow")
                return ""
        else:
            if response.status_code == 404:
                console.print(f" [NEW_API: не найден]", end="", style="yellow")
            elif response.status_code == 403:
                console.print(f" [NEW_API: нет доступа]", end="", style="red")
            else:
                console.print(f" [NEW_API: ошибка {response.status_code}]", end="", style="red")
            return ""
        
    except requests.exceptions.RequestException as e:
        console.print(f" [NEW_API: сеть {str(e)[:20]}]", end="", style="red")
        return ""
    except Exception as e:
        console.print(f" [NEW_API: ошибка {str(e)[:20]}]", end="", style="red")
        return ""


def extract_human_type(place: Dict[str, Any]) -> str:
    """Извлекает человекочитаемый тип заведения"""
    type_translations = {
        'bar': 'Бар',
        'restaurant': 'Ресторан', 
        'cafe': 'Кафе',
        'night_club': 'Ночной клуб',
        'pub': 'Паб',
        'establishment': 'Заведение',
        'food': 'Еда и питание',
        'point_of_interest': 'Достопримечательность',
        'meal_delivery': 'Доставка еды',
        'meal_takeaway': 'Еда на вынос',
        'store': 'Магазин',
        'lodging': 'Гостиница',
        'tourist_attraction': 'Туристическая достопримечательность',
        'shopping_mall': 'Торговый центр',
        'gas_station': 'Заправка',
        'parking': 'Парковка',
        'gym': 'Спортзал',
        'beauty_salon': 'Салон красоты',
        'hospital': 'Больница',
        'pharmacy': 'Аптека',
        'bank': 'Банк',
        'atm': 'Банкомат',
        'school': 'Школа',
        'university': 'Университет'
    }
    
    place_types = place.get('types', [])
    
    for place_type in place_types:
        if place_type in type_translations:
            return type_translations[place_type]
    
    if place_types:
        return place_types[0].replace('_', ' ').title()
    
    return ""

def find_menu_link(website_url: str) -> str:
    """Пытается найти ссылку на меню на веб-сайте заведения"""
    if not website_url:
        return ""
    
    try:
        menu_patterns = [
            r'href=["\']([^"\']*menu[^"\']*)["\']',
            r'href=["\']([^"\']*меню[^"\']*)["\']',
            r'href=["\']([^"\']*food[^"\']*)["\']',
            r'href=["\']([^"\']*carta[^"\']*)["\']',
            r'href=["\']([^"\']*dishes[^"\']*)["\']'
        ]
        
        headers = {
            'User-Agent': USER_AGENT
        }
        
        response = requests.get(website_url, headers=headers, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        
        html_content = response.text.lower()
        
        for pattern in menu_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            for match in matches:
                if not any(ext in match.lower() for ext in ['.js', '.css', '.png', '.jpg', '.gif']):
                    full_url = urljoin(website_url, match)
                    return full_url
                    
        return ""
        
    except Exception as e:
        return ""

class PlacesFinder:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.nearby_url = API_ENDPOINTS.get("nearby_search", "https://maps.googleapis.com/maps/api/place/nearbysearch/json")
        self.text_search_url = API_ENDPOINTS.get("text_search", "https://maps.googleapis.com/maps/api/place/textsearch/json")
        self.details_url = API_ENDPOINTS.get("place_details", "https://maps.googleapis.com/maps/api/place/details/json")
        
    def search_places_with_pagination(self, latitude: float, longitude: float, 
                                    radius_meters: int, place_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Поиск заведений с автоматической пагинацией для получения до 60 результатов"""
        all_places = []
        unique_place_ids = set()
        
        if USE_KEYWORD_SEARCH:
            console.log("🔍 Поиск по ключевым словам...")
            for i, keyword in enumerate(SEARCH_KEYWORDS, 1):
                console.log(f"   📝 Ключевое слово {i}/{len(SEARCH_KEYWORDS)}: '{keyword}'")
                keyword_places = self.search_by_keyword_with_pagination(
                    keyword, latitude, longitude, radius_meters
                )
                
                added_count = 0
                for place in keyword_places:
                    place_id = place.get('place_id')
                    place_types = place.get('types', [])
                    
                    if place_id and place_id not in unique_place_ids and place_type in place_types:
                        unique_place_ids.add(place_id)
                        all_places.append(place)
                        added_count += 1
                
                console.log(f"      ✅ Найдено {len(keyword_places)} мест, добавлено уникальных заведений типа '{place_type}': {added_count}")
                
                time.sleep(REQUEST_DELAYS.get("between_searches", 1))
        
        if USE_NEARBY_SEARCH:
            console.log("\n🌍 Поиск поблизости по типу...")
            nearby_places = self.search_nearby_with_pagination(
                latitude, longitude, radius_meters, place_type
            )
            
            new_places_count = 0
            for place in nearby_places:
                place_id = place.get('place_id')
                if place_id and place_id not in unique_place_ids:
                    unique_place_ids.add(place_id)
                    all_places.append(place)
                    new_places_count += 1
            
            console.log(f"   ✅ Найдено {len(nearby_places)} мест, добавлено новых: {new_places_count}")
        
        console.log(f"\n✅ Итого найдено уникальных заведений: {len(all_places)}")
        
        if FILTER_BY_BUSINESS_STATUS and all_places:
            all_places = self.enrich_places_with_details(all_places)
            
            operational_places = []
            for place in all_places:
                business_status = place.get('business_status')
                if business_status == REQUIRED_BUSINESS_STATUS:
                    operational_places.append(place)
            
            console.log(f"🏢 После фильтрации по статусу {REQUIRED_BUSINESS_STATUS}: {len(operational_places)} из {len(all_places)} заведений")
            all_places = operational_places
        elif all_places:
            all_places = self.enrich_places_with_details(all_places)
        
        return all_places
    
    def search_by_keyword_with_pagination(self, keyword: str, latitude: float, 
                                        longitude: float, radius_meters: int) -> List[Dict[str, Any]]:
        """Поиск заведений по ключевому слову с пагинацией"""
        all_places = []
        next_page_token = None
        page_number = 1
        
        while page_number <= 3:
            if page_number == 1:
                places, next_page_token = self.search_text_page_one(
                    keyword, latitude, longitude, radius_meters
                )
            else:
                if not next_page_token:
                    break
                    
                time.sleep(PAGE_DELAY)
                places, next_page_token = self.search_text_next_page(next_page_token)
            
            if places:
                all_places.extend(places)
            else:
                break
                
            if not USE_PAGINATION:
                break
            
            page_number += 1
        
        return all_places
    
    def search_nearby_with_pagination(self, latitude: float, longitude: float, 
                                    radius_meters: int, place_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Поиск заведений поблизости с автоматической пагинацией"""
        all_places = []
        next_page_token = None
        page_number = 1
        
        while page_number <= 3:
            if page_number == 1:
                places, next_page_token = self.search_places_page_one(
                    latitude, longitude, radius_meters, place_type
                )
            else:
                if not next_page_token:
                    break
                    
                time.sleep(PAGE_DELAY)
                places, next_page_token = self.search_places_next_page(next_page_token)
            
            if places:
                all_places.extend(places)
            else:
                break
                
            if not USE_PAGINATION:
                break
            
            page_number += 1
        
        return all_places
    
    def search_text_page_one(self, query: str, latitude: float, longitude: float, 
                           radius_meters: int) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Поиск первой страницы результатов через Text Search API"""
        params = {
            'query': query,
            'location': f"{latitude},{longitude}",
            'radius': radius_meters,
            'key': self.api_key,
            'language': LANGUAGE_CODE,
            'region': REGION_CODE
        }
            
        try:
            response = requests.get(self.text_search_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            # Валидация ответа с помощью Pydantic
            try:
                validated_response = PlacesApiResponse.model_validate(data)
                
                if validated_response.status != 'OK':
                    console.log(f"      ❌ Ошибка Text Search API: {validated_response.status} - {validated_response.error_message or 'Неизвестная ошибка'}", style="red")
                    return [], None
                    
                places = [place.model_dump() for place in validated_response.results]
                next_page_token = validated_response.next_page_token
                
                return places, next_page_token
                
            except ValidationError as e:
                console.log(f"Ошибка валидации ответа Text Search API: {e}", style="yellow")
                # Fallback к оригинальному поведению
                if data.get('status') != 'OK':
                    console.log(f"      ❌ Ошибка Text Search API: {data.get('status')} - {data.get('error_message', 'Неизвестная ошибка')}", style="red")
                    return [], None
                    
                places = data.get('results', [])
                next_page_token = data.get('next_page_token')
                
                return places, next_page_token
            
        except requests.exceptions.RequestException as e:
            console.log(f"      ❌ Ошибка сетевого запроса: {e}", style="red")
            return [], None
        except Exception as e:
            console.log(f"      ❌ Неожиданная ошибка: {e}", style="red")
            return [], None
    
    def search_text_next_page(self, page_token: str) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Поиск следующей страницы результатов Text Search по токену"""
        params = {
            'pagetoken': page_token,
            'key': self.api_key
        }
        
        try:
            response = requests.get(self.text_search_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            # Валидация ответа с помощью Pydantic
            try:
                validated_response = PlacesApiResponse.model_validate(data)
                
                if validated_response.status != 'OK':
                    if validated_response.status == 'INVALID_REQUEST':
                        time.sleep(RETRY_DELAY)
                        return self.search_text_next_page(page_token)
                    else:
                        console.log(f"      ❌ Ошибка Text Search API: {validated_response.status} - {validated_response.error_message or 'Неизвестная ошибка'}", style="red")
                        return [], None
                    
                places = [place.model_dump() for place in validated_response.results]
                next_page_token = validated_response.next_page_token
                
                return places, next_page_token
                
            except ValidationError as e:
                console.log(f"Ошибка валидации ответа Text Search API (next page): {e}", style="yellow")
                # Fallback к оригинальному поведению
                if data.get('status') != 'OK':
                    if data.get('status') == 'INVALID_REQUEST':
                        time.sleep(RETRY_DELAY)
                        return self.search_text_next_page(page_token)
                    else:
                        console.log(f"      ❌ Ошибка Text Search API: {data.get('status')} - {data.get('error_message', 'Неизвестная ошибка')}", style="red")
                        return [], None
                    
                places = data.get('results', [])
                next_page_token = data.get('next_page_token')
                
                return places, next_page_token
            
        except requests.exceptions.RequestException as e:
            console.log(f"      ❌ Ошибка сетевого запроса: {e}", style="red")
            return [], None
        except Exception as e:
            console.log(f"      ❌ Неожиданная ошибка: {e}", style="red")
            return [], None
    
    def get_place_details(self, place_id: str) -> Dict[str, Any]:
        """Получает подробную информацию о месте по place_id"""
        basic_fields = [
            'place_id', 'name', 'formatted_address', 'geometry', 'types',
            'business_status', 'url', 'vicinity'
        ]
        
        contact_fields = [
            'formatted_phone_number', 'international_phone_number', 
            'opening_hours', 'website'
        ]
        
        atmosphere_fields = [
            'rating', 'user_ratings_total', 'price_level'
        ]
        
        all_fields = basic_fields + contact_fields + atmosphere_fields
        fields_string = ','.join(all_fields)
        
        params = {
            'place_id': place_id,
            'fields': fields_string,
            'key': self.api_key,
            'language': LANGUAGE_CODE,
            'region': REGION_CODE
        }
        
        try:
            response = requests.get(self.details_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            # Валидация ответа с помощью Pydantic
            try:
                validated_response = PlaceDetailsResponse.model_validate(data)
                
                if validated_response.status != 'OK':
                    console.log(f"      ❌ Ошибка Place Details API: {validated_response.status} - {validated_response.error_message or 'Неизвестная ошибка'}", style="red")
                    return {}
                    
                return validated_response.result.model_dump() if validated_response.result else {}
                
            except ValidationError as e:
                console.log(f"Ошибка валидации ответа Place Details API: {e}", style="yellow")
                # Fallback к оригинальному поведению
                if data.get('status') != 'OK':
                    console.log(f"      ❌ Ошибка Place Details API: {data.get('status')} - {data.get('error_message', 'Неизвестная ошибка')}", style="red")
                    return {}
                    
                return data.get('result', {})
            
        except requests.exceptions.RequestException as e:
            console.log(f"      ❌ Ошибка сетевого запроса Details: {e}", style="red")
            return {}
        except Exception as e:
            console.log(f"      ❌ Неожиданная ошибка Details: {e}", style="red")
            return {}
    
    def enrich_places_with_details(self, places: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Обогащает список мест подробной информацией через Place Details API и новое Places API"""
        console.log(f"📋 Получение подробной информации для {len(places)} мест...")
        enriched_places = []
        
        for i, place in enumerate(places, 1):
            place_id = place.get('place_id')
            if not place_id:
                continue
                
            console.print(f"   {i:3d}/{len(places)} {place.get('name', 'Неизвестно')[:30]}...", end="")
            
            details = self.get_place_details(place_id)
            
            if details:
                enriched_place = {**place, **details}
                
                primary_type_display_name = get_primary_type_display_name(place_id, self.api_key)
                if primary_type_display_name:
                    enriched_place['primaryTypeDisplayName'] = primary_type_display_name
                else:
                    enriched_place['primaryTypeDisplayName'] = ""
                
                website = enriched_place.get('website', '')
                menu_link = find_menu_link(website)
                enriched_place['menu_link'] = menu_link
                
                enriched_places.append(enriched_place)
                console.print(" ✅", style="green")
            else:
                primary_type_display_name = get_primary_type_display_name(place_id, self.api_key)
                if primary_type_display_name:
                    place['primaryTypeDisplayName'] = primary_type_display_name
                else:
                    place['primaryTypeDisplayName'] = ""
                
                place['menu_link'] = ""
                
                enriched_places.append(place)
                console.print(" ❌", style="red")
                
            time.sleep(REQUEST_DELAYS.get("between_details", 0.1))
        
        console.log(f"✅ Получена подробная информация для {len(enriched_places)} мест")
        return enriched_places

    def search_places_page_one(self, latitude: float, longitude: float, 
                             radius_meters: int, place_type: Optional[str] = None) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Поиск первой страницы результатов через Nearby Search API"""
        params = {
            'location': f"{latitude},{longitude}",
            'radius': radius_meters,
            'key': self.api_key,
            'language': LANGUAGE_CODE,
            'region': REGION_CODE
        }
        
        if place_type:
            params['type'] = place_type
            
        try:
            response = requests.get(self.nearby_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            # Валидация ответа с помощью Pydantic
            try:
                validated_response = PlacesApiResponse.model_validate(data)
                
                if validated_response.status != 'OK':
                    console.log(f"❌ Ошибка Nearby Search API: {validated_response.status} - {validated_response.error_message or 'Неизвестная ошибка'}", style="red")
                    return [], None
                    
                places = [place.model_dump() for place in validated_response.results]
                next_page_token = validated_response.next_page_token
                
                return places, next_page_token
                
            except ValidationError as e:
                console.log(f"Ошибка валидации ответа Nearby Search API: {e}", style="yellow")
                # Fallback к оригинальному поведению
                if data.get('status') != 'OK':
                    console.log(f"❌ Ошибка Nearby Search API: {data.get('status')} - {data.get('error_message', 'Неизвестная ошибка')}", style="red")
                    return [], None
                    
                places = data.get('results', [])
                next_page_token = data.get('next_page_token')
                
                return places, next_page_token
            
        except requests.exceptions.RequestException as e:
            console.log(f"❌ Ошибка сетевого запроса: {e}", style="red")
            return [], None
        except Exception as e:
            console.log(f"❌ Неожиданная ошибка: {e}", style="red")
            return [], None
    
    def search_places_next_page(self, page_token: str) -> tuple[List[Dict[str, Any]], Optional[str]]:
        """Поиск следующей страницы результатов Nearby Search по токену"""
        params = {
            'pagetoken': page_token,
            'key': self.api_key
        }
        
        try:
            response = requests.get(self.nearby_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            # Валидация ответа с помощью Pydantic
            try:
                validated_response = PlacesApiResponse.model_validate(data)
                
                if validated_response.status != 'OK':
                    if validated_response.status == 'INVALID_REQUEST':
                        console.log("   ⚠️ Токен еще не активен, повторная попытка...", style="yellow")
                        time.sleep(RETRY_DELAY)
                        return self.search_places_next_page(page_token)
                    else:
                        console.log(f"❌ Ошибка Nearby Search API: {validated_response.status} - {validated_response.error_message or 'Неизвестная ошибка'}", style="red")
                        return [], None
                    
                places = [place.model_dump() for place in validated_response.results]
                next_page_token = validated_response.next_page_token
                
                return places, next_page_token
                
            except ValidationError as e:
                console.log(f"Ошибка валидации ответа Nearby Search API (next page): {e}", style="yellow")
                # Fallback к оригинальному поведению
                if data.get('status') != 'OK':
                    if data.get('status') == 'INVALID_REQUEST':
                        console.log("   ⚠️ Токен еще не активен, повторная попытка...", style="yellow")
                        time.sleep(RETRY_DELAY)
                        return self.search_places_next_page(page_token)
                    else:
                        console.log(f"❌ Ошибка Nearby Search API: {data.get('status')} - {data.get('error_message', 'Неизвестная ошибка')}", style="red")
                        return [], None
                    
                places = data.get('results', [])
                next_page_token = data.get('next_page_token')
                
                return places, next_page_token
            
        except requests.exceptions.RequestException as e:
            console.log(f"❌ Ошибка сетевого запроса: {e}", style="red")
            return [], None
        except Exception as e:
            console.log(f"❌ Неожиданная ошибка: {e}", style="red")
            return [], None
    
    def filter_places_by_type(self, places: List[Dict[str, Any]], target_type: str) -> List[Dict[str, Any]]:
        """Фильтрует заведения по наличию определенного типа в списке types"""
        filtered_places = []
        
        for place in places:
            place_types = place.get('types', [])
            if target_type in place_types:
                filtered_places.append(place)
        
        console.log(f"🔍 После фильтрации по типу '{target_type}': {len(filtered_places)} заведений")
        return filtered_places
    
    def sort_places_by_reviews(self, places: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Сортирует заведения по количеству отзывов (от большего к меньшему)"""
        return sorted(places, key=lambda x: x.get('user_ratings_total', 0), reverse=True)
    
    def display_places(self, places: List[Dict[str, Any]]) -> None:
        """Выводит информацию о заведениях на экран"""
        if not places:
            console.log("❌ Заведения не найдены", style="red")
            return
            
        console.log(f"\n{'='*80}")
        console.log(f"НАЙДЕННЫЕ ЗАВЕДЕНИЯ (отсортированы по количеству отзывов)")
        console.log(f"{'='*80}")
        
        for i, place in enumerate(places, 1):
            name = place.get('name', 'Неизвестно')
            address = place.get('formatted_address', place.get('vicinity', 'Адрес не указан'))
            rating = place.get('rating', 0)
            reviews_count = place.get('user_ratings_total', 0)
            place_types = place.get('types', [])
            primary_type = place_types[0] if place_types else 'Не указан'
            place_id = place.get('place_id', 'Не указан')
            
            console.log(f"\n{i:2d}. {name}")
            console.log(f"    📍 {address}")
            console.log(f"    ⭐ Рейтинг: {rating}/5.0")
            console.log(f"    📝 Отзывов: {reviews_count:,}")
            
            google_maps_url = place.get('url', f"https://www.google.com/maps/place/?q=place_id:{place_id}")
            console.log(f"    🔗 Google Maps: {google_maps_url}")
            
            opening_hours = place.get('opening_hours', {})
            weekday_text = opening_hours.get('weekday_text', [])
            if weekday_text:
                print(f"    � Часы работы:")
                for day_hours in weekday_text:
                    print(f"       {day_hours}")
            else:
                print(f"    🕒 Часы работы: Не указаны")
            
            website = place.get('website')
            if website:
                print(f"    🌐 Официальный сайт: {website}")
            else:
                print(f"    🌐 Официальный сайт: Не указан")
                
            types_text = ', '.join(place_types) if place_types else 'Не указаны'
            print(f"    🏷️ Типы: {types_text}")
            
            primary_type_display_name = place.get('primaryTypeDisplayName', '')
            if primary_type_display_name:
                print(f"    🏢 Тип заведения: {primary_type_display_name}")
            else:
                human_type = extract_human_type(place)
                if human_type:
                    print(f"    🏢 Тип заведения: {human_type} (fallback)")
            
            business_status = place.get('business_status', 'НЕ УКАЗАН')
            print(f"    🏢 Статус бизнеса: {business_status}")
    
    def save_to_excel(self, places: List[Dict[str, Any]], filename: Union[str, Path]) -> None:
        """Сохраняет результаты в Excel файл"""
        if not places:
            console.log("❌ Нет данных для сохранения", style="red")
            return
        
        filepath = Path(filename) if isinstance(filename, str) else filename
        
        excel_data = []
        for i, place in enumerate(places, 1):
            name = place.get('name', 'Неизвестно')
            place_types = place.get('types', [])
            primary_type = place_types[0] if place_types else ''
            rating = place.get('rating', 0)
            reviews_count = place.get('user_ratings_total', 0)
            place_id = place.get('place_id', '')
            address = place.get('formatted_address', place.get('vicinity', ''))
            google_maps_url = place.get('url', f"https://www.google.com/maps/place/?q=place_id:{place_id}")
            opening_hours = place.get('opening_hours', {})
            weekday_text = opening_hours.get('weekday_text', [])
            if weekday_text:
                formatted_schedule = "Часы работы: " + ", ".join(weekday_text)
            else:
                formatted_schedule = "Часы работы не указаны"
            website = place.get('website', '')
            types_text = ', '.join(place_types)
            
            primary_type_display_name = place.get('primaryTypeDisplayName', '')
            if primary_type_display_name:
                display_type = primary_type_display_name
            else:
                display_type = extract_human_type(place)
            
            excel_data.append({
                '№': i,
                'Название': name,
                'Основной тип': primary_type,
                'Тип заведения': display_type,
                'Рейтинг': rating,
                'Количество отзывов': reviews_count,
                'Ссылка на Google Maps': google_maps_url,
                'Адрес': address,
                'Часы работы': formatted_schedule,
                'Официальный сайт': website,
                'Типы': types_text
            })
        
        df = pd.DataFrame(excel_data)
        
        try:
            df.to_excel(filepath, index=False, engine='openpyxl')
            console.log(f"📊 Excel файл сохранен: '{filepath}'")
        except ImportError:
            console.log("⚠️  Для создания Excel файлов установите: pip install openpyxl", style="yellow")
            csv_filepath = filepath.with_suffix('.csv')
            df.to_csv(csv_filepath, index=False, encoding='utf-8')
            console.log(f"📊 CSV файл сохранен: '{csv_filepath}'")
        except Exception as e:
            console.log(f"❌ Ошибка создания Excel файла: {e}", style="red")
    
    def save_to_json(self, places: List[Dict[str, Any]], filename: Union[str, Path]) -> None:
        """Сохраняет результаты в JSON файл"""
        filepath = Path(filename) if isinstance(filename, str) else filename
        
        try:
            with filepath.open('w', encoding='utf-8') as f:
                json.dump({
                    "search_parameters": {
                        "center_latitude": CENTER_LATITUDE,
                        "center_longitude": CENTER_LONGITUDE,
                        "radius_km": SEARCH_RADIUS_KM,
                        "place_type": PLACE_TYPE,
                        "use_keyword_search": USE_KEYWORD_SEARCH,
                        "use_nearby_search": USE_NEARBY_SEARCH,
                        "search_keywords": SEARCH_KEYWORDS if USE_KEYWORD_SEARCH else [],
                        "use_pagination": USE_PAGINATION
                    },
                    "results_count": len(places),
                    "places": places
                }, f, indent=2, ensure_ascii=False)
            
            console.log(f"💾 JSON файл сохранен: '{filepath}'")
        except Exception as e:
            console.log(f"❌ Ошибка создания JSON файла: {e}", style="red")
    
    def print_statistics(self, places: List[Dict[str, Any]]) -> None:
        """Выводит статистику по найденным заведениям"""
        if not places:
            return
            
        total_reviews = sum(place.get('user_ratings_total', 0) for place in places)
        ratings = [place.get('rating', 0) for place in places if place.get('rating', 0) > 0]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        console.log(f"\n{'='*60}")
        console.log(f"📈 СТАТИСТИКА:")
        console.log(f"   Всего заведений: {len(places)}")
        console.log(f"   Общее количество отзывов: {total_reviews:,}")
        console.log(f"   Средний рейтинг: {avg_rating:.2f}/5.0")
        if places:
            leader = places[0]
            leader_name = leader.get('name', 'Неизвестно')
            leader_reviews = leader.get('user_ratings_total', 0)
            console.log(f"   Лидер по отзывам: {leader_name} ({leader_reviews:,} отзывов)")


def main() -> None:
    """Основная функция программы"""
    console.log("="*80)
    console.log("УНИВЕРСАЛЬНЫЙ ПОИСК ЗАВЕДЕНИЙ")
    console.log("="*80)
    console.log(f"📍 Центр поиска: {CENTER_LATITUDE}, {CENTER_LONGITUDE}")
    console.log(f"📏 Радиус поиска: {SEARCH_RADIUS_KM} км")
    console.log(f"🏷️ Тип заведений: {PLACE_TYPE}")
    console.log(f"📝 Поиск по ключевым словам: {'ВКЛ' if USE_KEYWORD_SEARCH else 'ВЫКЛ'}")
    console.log(f"🌍 Поиск поблизости: {'ВКЛ' if USE_NEARBY_SEARCH else 'ВЫКЛ'}")
    console.log(f"🔄 Пагинация: {'ВКЛ (до 60 результатов на запрос)' if USE_PAGINATION else 'ВЫКЛ (только 20 результатов на запрос)'}")
    console.log("-"*80)
    
    if USE_KEYWORD_SEARCH:
        console.log("📝 Ключевые слова для поиска:")
        for i, keyword in enumerate(SEARCH_KEYWORDS, 1):
            console.log(f"   {i:2d}. {keyword}")
        console.log("-"*80)
    
    console.log("💡 Для изменения параметров отредактируйте переменные в начале файла:")
    console.log(f"   • SEARCH_RADIUS_KM = {SEARCH_RADIUS_KM}")
    console.log(f"   • PLACE_TYPE = '{PLACE_TYPE}'")
    console.log(f"   • LANGUAGE_CODE = '{LANGUAGE_CODE}' (язык ответов)")
    console.log(f"   • REGION_CODE = '{REGION_CODE}' (регион поиска)")
    console.log(f"   • USE_KEYWORD_SEARCH = {USE_KEYWORD_SEARCH}")
    console.log(f"   • USE_NEARBY_SEARCH = {USE_NEARBY_SEARCH}")
    console.log(f"   • USE_PAGINATION = {USE_PAGINATION}")
    console.log(f"   • FILTER_BY_BUSINESS_STATUS = {FILTER_BY_BUSINESS_STATUS}")
    console.log("-"*80)
    
    finder = PlacesFinder(API_KEY)
    
    radius_meters = SEARCH_RADIUS_KM * 1000
    
    # Ищем заведения
    places = finder.search_places_with_pagination(
        latitude=CENTER_LATITUDE,
        longitude=CENTER_LONGITUDE,
        radius_meters=radius_meters,
        place_type=PLACE_TYPE
    )
    
    if not places:
        console.log("❌ Заведения не найдены", style="red")
        return
    
    console.log(f"\n✅ Найдено {len(places)} уникальных заведений")
    
    filtered_places = []
    for place in places:
        place_types = place.get('types', [])
        if PLACE_TYPE in place_types:
            filtered_places.append(place)
    
    if not filtered_places:
        console.log(f"❌ После фильтрации по типу '{PLACE_TYPE}' заведения не найдены", style="red")
        console.log("💡 Возможно, стоит изменить критерии поиска или проверить правильность типа заведения")
        console.log(f"💡 Поддерживаемые типы: restaurant, bar, cafe, bakery, night_club, и др.")
        return
    
    if len(filtered_places) < len(places):
        console.log(f"🔍 После фильтрации по типу '{PLACE_TYPE}' осталось {len(filtered_places)} из {len(places)} заведений")
    
    places = filtered_places
    
    places = finder.sort_places_by_reviews(places)
    
    finder.display_places(places)
    
    finder.print_statistics(places)
    
    # Используем pathlib для работы с файлами
    excel_filename = Path(f"places_{PLACE_TYPE}_{SEARCH_RADIUS_KM}km_keywords.xlsx")
    json_filename = Path(f"places_{PLACE_TYPE}_{SEARCH_RADIUS_KM}km_keywords.json")
    
    finder.save_to_excel(places, excel_filename)
    finder.save_to_json(places, json_filename)
    
    console.log(f"\n✅ Поиск завершен! Найдено {len(places)} уникальных заведений типа '{PLACE_TYPE}'.")


if __name__ == "__main__":
    main()
