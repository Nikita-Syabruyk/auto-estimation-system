import requests
import json

def test_analyze():
    url = "http://localhost:5000/analyze"
    
    # Пример текста для анализа
    sample_text = """
    Требуется разработать систему учета сотрудников.
    Функционал:
    1. Добавление новых сотрудников (ФИО, должность, отдел, дата приема)
    2. Редактирование информации о сотрудниках
    3. Увольнение сотрудников с указанием даты и причины
    4. Формирование отчетов по отделам
    5. Экспорт данных в Excel
    
    Необходима интеграция с Active Directory для аутентификации.
    Система должна работать на веб-интерфейсе.
    """
    
    data = {
        "text": sample_text,
        "filename": "требования_системы_учета.txt"
    }
    
    try:
        response = requests.post(url, json=data, timeout=30)
        print(f"Статус: {response.status_code}")
        print("Ответ сервера:")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    test_analyze()