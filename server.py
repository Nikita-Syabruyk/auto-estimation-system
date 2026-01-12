from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os
from dotenv import load_dotenv
import json
import logging

# Загружаем переменные окружения
load_dotenv()

app = Flask(__name__)
CORS(app)  # Разрешаем запросы от 1С

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Получаем API ключ из переменных окружения
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "ваш_ключ_здесь")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

def analyze_text_with_deepseek(text, filename=""):
    """
    Анализирует текст с помощью DeepSeek API и возвращает оценку трудозатрат
    """
    try:
        # Системный промпт для структурированного ответа
        system_prompt = """Ты - эксперт по оценке трудозатрат в разработке программного обеспечения.
        Проанализируй предоставленный текст и оцени время, необходимое для реализации описанного функционала.
        
        ВЕРНИ ОТВЕТ ТОЛЬКО В ФОРМАТЕ JSON со следующей структурой:
        {
            "tasks": [
                {
                    "description": "Краткое описание задачи",
                    "estimated_hours": число,
                    "complexity": "Низкая/Средняя/Высокая",
                    "task_type": "Разработка/Тестирование/Документирование/Анализ/Дизайн",
                    "confidence": число от 0.1 до 1.0
                }
            ],
            "total_hours": общая сумма часов,
            "summary": "Краткое описание оценки"
        }
        
        Правила оценки:
        1. Разбей текст на отдельные задачи
        2. Для каждой задачи оцени время в часах
        3. Учитывай сложность реализации
        4. Укажи тип задачи
        5. Оцени свою уверенность в оценке
        
        Пример оценки:
        - Простая форма ввода: 4-8 часов
        - Интеграция с API: 8-16 часов
        - Работа с базой данных: 12-24 часа
        - Сложный интерфейс: 16-32 часа"""
        
        # Формируем сообщение пользователя
        user_message = f"Проанализируй следующие требования и оцени трудозатраты:\n\n{text}"
        
        if filename:
            user_message += f"\n\nИмя файла: {filename}"
        
        # Подготавливаем запрос к DeepSeek
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "max_tokens": 4000,
            "temperature": 0.3,
            "response_format": {"type": "json_object"}
        }
        
        logger.info(f"Отправка запроса к DeepSeek API...")
        response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=60)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]
            
            try:
                # Парсим JSON ответ
                parsed_response = json.loads(ai_response)
                
                # Валидация структуры ответа
                if "tasks" in parsed_response:
                    # Рассчитываем общее количество часов, если не предоставлено
                    if "total_hours" not in parsed_response:
                        total = sum(task.get("estimated_hours", 0) for task in parsed_response["tasks"])
                        parsed_response["total_hours"] = total
                    
                    logger.info(f"Успешно проанализировано {len(parsed_response['tasks'])} задач")
                    return {
                        "success": True,
                        "data": parsed_response,
                        "source": "DeepSeek API"
                    }
                else:
                    # Если нет структурированных задач, создаем общую оценку
                    return create_fallback_response(text)
                    
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON: {e}")
                logger.error(f"Ответ AI: {ai_response[:500]}")
                return create_fallback_response(text)
                
        else:
            logger.error(f"Ошибка API DeepSeek: {response.status_code} - {response.text}")
            return create_fallback_response(text)
            
    except Exception as e:
        logger.error(f"Исключение при анализе: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "data": create_fallback_response(text)["data"]
        }

def create_fallback_response(text):
    """
    Создает резервную оценку, если DeepSeek недоступен
    """
    logger.info("Используем резервный алгоритм оценки")
    
    # Простой алгоритмический расчет
    word_count = len(text.split())
    
    # Базовый расчет: примерно 1 час на 100 слов
    base_hours = max(word_count / 100, 4)
    
    # Корректировка на сложность
    complexity_multiplier = 1.0
    text_lower = text.lower()
    
    complexity_keywords = {
        "интеграция": 1.5,
        "api": 1.3,
        "база данных": 1.4,
        "аутентификация": 1.2,
        "отчет": 1.1,
        "интерфейс": 1.2,
        "алгоритм": 1.3,
        "шифрование": 1.5
    }
    
    for keyword, multiplier in complexity_keywords.items():
        if keyword in text_lower:
            complexity_multiplier *= multiplier
    
    total_hours = round(base_hours * complexity_multiplier, 1)
    
    return {
        "success": True,
        "data": {
            "tasks": [
                {
                    "description": "Общая оценка проекта (резервный расчет)",
                    "estimated_hours": total_hours,
                    "complexity": "Средняя",
                    "task_type": "Общая оценка",
                    "confidence": 0.6
                }
            ],
            "total_hours": total_hours,
            "summary": f"Резервная оценка на основе анализа текста ({word_count} слов)"
        },
        "source": "Резервный алгоритм"
    }

@app.route('/health', methods=['GET'])
def health_check():
    """Проверка работоспособности сервера"""
    return jsonify({
        "status": "healthy",
        "service": "AI Estimation Service",
        "version": "1.0.0"
    })

@app.route('/analyze', methods=['POST'])
def analyze_text():
    """
    Основной endpoint для анализа текста
    """
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({
                "success": False,
                "error": "Требуется параметр 'text'"
            }), 400
        
        text = data['text']
        filename = data.get('filename', '')
        
        logger.info(f"Получен запрос на анализ: {filename}, длина текста: {len(text)} символов")
        
        # Анализируем текст
        result = analyze_text_with_deepseek(text, filename)
        
        # Добавляем метаданные
        result["metadata"] = {
            "text_length": len(text),
            "filename": filename,
            "model_used": "deepseek-chat"
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Ошибка обработки запроса: {str(e)}")
        return jsonify({
            "success": False,
            "error": f"Внутренняя ошибка сервера: {str(e)}"
        }), 500

@app.route('/simple_analyze', methods=['POST'])
def simple_analyze():
    """
    Упрощенный endpoint для быстрой оценки
    """
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({
                "success": False,
                "error": "Текст не предоставлен"
            }), 400
        
        # Быстрая оценка по количеству слов
        word_count = len(text.split())
        estimated_hours = max(round(word_count / 50, 1), 2)  # ~1 час на 50 слов
        
        return jsonify({
            "success": True,
            "estimated_hours": estimated_hours,
            "word_count": word_count,
            "complexity": "Быстрая оценка"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

if __name__ == '__main__':
    # Создаем .env файл если его нет
    if not os.path.exists('.env'):
        with open('.env', 'w') as f:
            f.write('DEEPSEEK_API_KEY=ваш_ключ_здесь\n')
        print("Создан файл .env. Пожалуйста, добавьте ваш API ключ DeepSeek.")
    
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('DEBUG', 'True').lower() == 'true'
    
    print(f"Запуск сервера на порту {port}")
    print(f"Debug режим: {debug_mode}")
    print(f"API ключ загружен: {'Да' if DEEPSEEK_API_KEY != 'ваш_ключ_здесь' else 'Нет (используйте .env файл)'}")
    
    app.run(host='0.0.0.0', port=port, debug=debug_mode)