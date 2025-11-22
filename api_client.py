'''
Скрипт для комфортной работы с API-запросами 2gis (вытаскивает из ответа токен):
    1. Создает избранное место с данными: title, lat, lon, color;
    2. Получает свежий токен (живёт 2 сек.);
    3. Отправляет POST-запрос на /v1/favorites;
    4. Получаем ответ с бэка: код статуса, JSON, заголовки.
'''

import requests
import json  # для безопасного парсинга JSON

# 🔗 Правильный URL: с ДЕФИСОМ, а не пробелом! (regions-test, не regions test)
BASE_URL = 'https://regions-test.2gis.com'

def get_auth_token() -> str:
    # Отправляем POST-запрос для получения токена:
    url = f'{BASE_URL}/v1/auth/tokens'
    response = requests.post(url, timeout=10)
    response.raise_for_status()  # ✅ Исправлено: вызываем у объекта response, а не у модуля requests

    # Получаем заголовок из ответа Set-Cookie:
    set_cookie = response.headers.get('Set-Cookie')
    if not set_cookie:
        raise ValueError('Set-Cookie header not found in auth response')

    # Извлекаем токен из заголовка ответа Set-Cookie и возвращаем его:
    token_part = set_cookie.split(';')[0]  # Берём часть до первой точки с запятой: "token=abc123"
    token_value = token_part.split('=', 1)[1]  # Берём всё после первого '='
    return token_value

def create_favorite(title: str, lat: float, lon: float, color: str = None) -> dict:
    # Отправляем POST-запрос для создания избранного места (по умолчанию — без color):
    token = get_auth_token()
    cookies = {'token': token}

    data = {
        'title': title,
        'lat': lat,
        'lon': lon,
    }
    if color is not None:
        data['color'] = color

    url = f'{BASE_URL}/v1/favorites'
    response = requests.post(url, data=data, cookies=cookies, timeout=10)

    # Безопасно пытаемся распарсить JSON (сервер может вернуть пустой ответ при 400/401):
    try:
        response_json = response.json()
    except (ValueError, json.JSONDecodeError):
        response_json = None  # Если не JSON — ставим None, чтобы не падать

    # Собираем и возвращаем полученную информацию от сервера:
    return {
        'status_code': response.status_code,
        'response_json': response_json,       # Может быть None, если ответ не JSON
        'response_text': response.text,       # Показать сырой текст если JSON не распарсится
        'headers': dict(response.headers),
    }