BUGS = []

def record_bug(test_id: str, description: str, actual: str, expected: str):
    """Добавляет баг в глобальный список (для отчёта)."""
    BUGS.append({
        "id": test_id,
        "description": description,
        "actual": actual,
        "expected": expected
    })