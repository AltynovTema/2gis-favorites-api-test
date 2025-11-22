# test_favorites_api.py

import re
import pytest
import requests
import os
from datetime import datetime
from api_client import create_favorite, get_auth_token, BASE_URL

# Глобальное хранилище багов
_RECORDED_BUGS = []


@pytest.fixture(scope="session", autouse=True)
def manage_bug_reports():
    """Создаёт баг-репорты в формате, заданном в ТЗ."""
    global _RECORDED_BUGS
    _RECORDED_BUGS = []
    yield

    if not _RECORDED_BUGS:
        print("\n✅ Багов не обнаружено.")
        return

    os.makedirs("bug_reports", exist_ok=True)

    for bug in _RECORDED_BUGS:
        bug_id = bug["id"]
        description = bug["description"]
        actual = bug["actual"]
        expected = bug["expected"]

        if bug_id == "BUG-003":
            title = "Сервер отклоняет title длиной 1 символ"
            steps_title = '"А"'
            steps_lat = "0.0"
            steps_lon = "0.0"
        elif bug_id == "BUG-006":
            title = "Сервер принимает title длиной 1000 символов (макс. — 999)"
            steps_title = '"A" * 1000'
            steps_lat = "55.0"
            steps_lon = "82.9"
        else:
            title = description
            steps_title = '"Тест"'
            steps_lat = "55.0"
            steps_lon = "82.9"

        report_content = f"""**Название**: Баг-репорт {bug_id}. {title}  
**ID**: {bug_id}  
**Статус**: New   
**Дата создания**: {datetime.now().strftime('%d.%m.%Y')}  
**API**: https://regions-test.2gis.com  
**Клиент**: Python requests  
**Описание**: {description}  
**Шаги для воспроизведения**:
1. Получить валидный сессионный токен через POST /v1/auth/tokens.  
2. Отправить POST-запрос к /v1/favorites с телом, содержащим:  
   - title: {steps_title}  
   - lat: {steps_lat}  
   - lon: {steps_lon}  
3. Проверить HTTP-статус ответа.  

**Фактический результат**:
{actual}  
**Ожидаемый результат**:
{expected}  
"""

        filename = f"bug_reports/{bug_id}.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report_content)

        print(f"\n‼️Баг-репорт сохранён: {filename} ‼️")

    print(f"\n📕 Создано {len(_RECORDED_BUGS)} баг-репорт(ов) в папке 'bug_reports'.")


def record_bug(test_id: str, description: str, actual: str, expected: str):
    _RECORDED_BUGS.append({
        "id": test_id,
        "description": description,
        "actual": actual,
        "expected": expected
    })


def update_test_case_status(test_id: str, status: str):
    """Обновляет статус тест-кейса по шаблону: ищет заголовок, затем первую строку 'Статус: ...' после него."""
    try:
        with open("TEST_CASES.md", "r", encoding="utf-8") as f:
            content = f.read()

        # Разделяем на строки
        lines = content.splitlines(keepends=True)

        inside = False
        for i, line in enumerate(lines):
            # Начинаем отслеживать после заголовка с test_id
            if line.startswith("### ") and test_id in line:
                inside = True
                continue

            # Если внутри нужного тест-кейса и нашли строку статуса
            if inside and line.strip().startswith("Статус:"):
                lines[i] = f"Статус: {status}\n"
                with open("TEST_CASES.md", "w", encoding="utf-8") as f:
                    f.writelines(lines)
                return

            # Если вышли за пределы текущего тест-кейса — останавливаемся
            if inside and line.startswith("### "):
                break

        # Если не нашли — попробуем глобальную замену (на случай форматирования)
        if f"Статус: Not Tested" in content:
            # Заменяем ТОЛЬКО первую подходящую строку после заголовка
            pattern = rf"(###\s*{re.escape(test_id)}[\s\S]*?Статус:\s*)Not Tested"
            new_content, count = re.subn(pattern, rf"\1{status}", content, count=1, flags=re.IGNORECASE)
            if count > 0:
                with open("TEST_CASES.md", "w", encoding="utf-8") as f:
                    f.write(new_content)
                return

    except Exception as e:
        pass  # Не критично


# === ТЕСТЫ ===

def test_tc_api_001_valid_place_creation():
    result = create_favorite("Офис 2GIS", 55.028254, 82.918501)
    try:
        assert result["status_code"] == 200
        resp = result["response_json"]
        assert resp is not None
        assert resp["title"] == "Офис 2GIS"
        assert resp["lat"] == 55.028254
        assert resp["lon"] == 82.918501
        assert resp["color"] is None
        assert isinstance(resp["id"], (int, float))
        assert isinstance(resp["created_at"], str) and len(resp["created_at"]) > 10
        update_test_case_status("TC-API-001", "Pass")
    except Exception:
        update_test_case_status("TC-API-001", "Fail")
        raise


def test_tc_api_002_valid_color_red():
    result = create_favorite("Красная площадь", 55.75, 37.62, "RED")
    try:
        assert result["status_code"] == 200
        resp = result["response_json"]
        assert resp is not None
        assert resp["color"] == "RED"
        update_test_case_status("TC-API-002", "Pass")
    except Exception:
        update_test_case_status("TC-API-002", "Fail")
        raise


def test_tc_api_003_title_min_length():
    result = create_favorite("А", 0.0, 0.0)
    try:
        assert result["status_code"] == 200, f"Сервер должен принимать title из 1 символа (получен {result['status_code']})"
        update_test_case_status("TC-API-003", "Pass")
    except Exception:
        record_bug("BUG-003", "Сервер отклоняет title длиной 1 символ",
                   f"Статус: {result['status_code']}", "Статус: 200")
        update_test_case_status("TC-API-003", "Fail")
        raise


def test_tc_api_004_no_token():
    response = requests.post(f"{BASE_URL}/v1/favorites", data={"title": "Тест", "lat": 55.0, "lon": 82.9})
    try:
        assert response.status_code in (401, 403)
        update_test_case_status("TC-API-004", "Pass")
    except Exception:
        update_test_case_status("TC-API-004", "Fail")
        raise


def test_tc_api_005_empty_or_missing_title():
    try:
        token = get_auth_token()
        r1 = requests.post(f"{BASE_URL}/v1/favorites", data={"lat": 55.0, "lon": 82.9}, cookies={"token": token})
        assert r1.status_code == 400
        r2 = requests.post(f"{BASE_URL}/v1/favorites", data={"title": "", "lat": 55.0, "lon": 82.9}, cookies={"token": token})
        assert r2.status_code == 400
        update_test_case_status("TC-API-005", "Pass")
    except Exception:
        update_test_case_status("TC-API-005", "Fail")
        raise


def test_tc_api_006_title_1000_chars():
    long_title = "A" * 1000
    token = get_auth_token()
    response = requests.post(
        f"{BASE_URL}/v1/favorites",
        data={"title": long_title, "lat": 55.0, "lon": 82.9},
        cookies={"token": token}
    )
    try:
        assert response.status_code == 400, "Сервер должен отклонять title > 999 символов"
        update_test_case_status("TC-API-006", "Pass")
    except Exception:
        record_bug("BUG-006", "Сервер принимает title длиной 1000 символов (макс. — 999)",
                   "Статус: 200", "Статус: 400")
        update_test_case_status("TC-API-006", "Fail")
        raise


def test_tc_api_007_invalid_color():
    try:
        token = get_auth_token()
        for color in ["PURPLE", "ORANGE"]:
            r = requests.post(
                f"{BASE_URL}/v1/favorites",
                data={"title": "Тест", "lat": 55.0, "lon": 82.9, "color": color},
                cookies={"token": token}
            )
            assert r.status_code == 400
        update_test_case_status("TC-API-007", "Pass")
    except Exception:
        update_test_case_status("TC-API-007", "Fail")
        raise


def test_tc_api_008_invalid_lat_91():
    try:
        token = get_auth_token()
        r = requests.post(
            f"{BASE_URL}/v1/favorites",
            data={"title": "Тест", "lat": 91.0, "lon": 82.9},
            cookies={"token": token}
        )
        assert r.status_code == 400
        update_test_case_status("TC-API-008", "Pass")
    except Exception:
        update_test_case_status("TC-API-008", "Fail")
        raise