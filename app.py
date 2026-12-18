from flask import Flask,render_template,url_for, request, jsonify,redirect
from dotenv import load_dotenv
from google import genai
from datetime import datetime
from news import get_news
from database import create_chat, get_chats, add_message, get_messages,add_memory, get_memories, count_user_messages,update_chat_title,get_character_state, update_character_state,get_character_note, update_character_note,add_message_source, get_message_sources,get_adaptation_settings,update_adaptation_setting,get_adaptation_history,reset_adaptation_settings,get_chat_title
import os
import json

load_dotenv() #чтобы Python прочитал файл .env

api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(
    api_key=api_key,
    http_options=genai.types.HttpOptions(
        retry_options=genai.types.HttpRetryOptions(
            attempts=3,
            initial_delay=2.0,
            max_delay=8.0,
            http_status_codes=[408, 429, 500, 502, 503, 504, 529]
        )
    )
)


def generate_with_retry(**kwargs):
    return client.models.generate_content(**kwargs)
#чтобы Python самостоятельно открывал alan_instruction.txt и забирал оттуда весь текст,
with open("alan_instruction.txt", "r", encoding="utf-8") as file:
    alan_instruction = file.read()




def parse_gemini_json(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Пустой ответ Gemini")

    result = json.loads(text.strip())

    if not isinstance(result, dict):
        raise ValueError("Ответ Gemini должен быть JSON-объектом")

    answer = result.get("answer")
    source_ids = result.get("source_ids", [])

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("В ответе отсутствует текст answer")

    if not isinstance(source_ids, list):
        raise ValueError("source_ids должен быть списком")

    if not all(isinstance(item, str) for item in source_ids):
        raise ValueError("Некорректные source_ids")

    return {
        "answer": answer.strip(),
        "source_ids": source_ids
    }

def extract_memories(messages):
    conversation = []

    for msg in messages:
        if msg[2] == "user":
            role = "Пользователь"
        else:
            role = "Алан"

        conversation.append(f"{role}: {msg[3]}")

    conversation_text = "\n".join(conversation)

    prompt = f"""
    Проанализируй переписку и выдели важные факты,
    которые стоит сохранить для будущих разговоров.

    Категории:
    - user — факты о пользователе;
    - alan — факты об Алане;
    - friends — факты о друзьях и окружении.

    Не сохраняй случайные фразы, временные события
    и предположения. Не придумывай факты.

    Верни результат строго в формате JSON:
    [
        {{
            "content": "Факт",
            "category": "user"
        }}
    ]

    Если важных фактов нет, верни пустой список [].

    Переписка:
    {conversation_text}
    """

    try:
        response = generate_with_retry(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )

        if not response.text or not response.text.strip():
            raise ValueError("Gemini вернул пустой ответ")

        memories = json.loads(response.text)

        if not isinstance(memories, list):
            raise ValueError("Ожидался список воспоминаний")

        for memory in memories:
            if not isinstance(memory, dict):
                continue

            content = memory.get("content")
            category = memory.get("category")

            if (
                isinstance(content, str)
                and content.strip()
                and category in ["user", "alan", "friends"]
            ):
                add_memory(content.strip(), category)

    except Exception as error:
        print("Ошибка извлечения воспоминаний:", error)



def generate_character_note(messages):
    conversation = []

    for msg in messages[-16:]:
        if msg[2] == "user":
            role = "Пользователь"
        else:
            role = "Алан"

        conversation.append(f"{role}: {msg[3]}")

    conversation_text = "\n".join(conversation)

    prompt = f"""
    Ты — Алан. Напиши короткую заметку о том,
    что происходит в твоей жизни.

    Используй свою биографию и последние события переписки.
    Можешь рассказать об учёбе, друзьях, Айяле,
    музыке, работе диджеем или планах.

    Не обязательно упоминать пользователя.
    Не пересказывай переписку дословно.
    Не придумывай события, которые не происходили.
    Если в переписке нет новых событий, можешь
    рассказать о своих обычных занятиях и планах,
    опираясь на биографию.

    Напиши 1–3 предложения от первого лица.
    Верни только текст заметки, без заголовка и кавычек.

    Последняя переписка:
    {conversation_text}
    """

    try:
        response = generate_with_retry(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                system_instruction=alan_instruction
            )
        )

        note = response.text.strip()
        print("Новая заметка:", note)

        if note:
            update_character_note(note)

    except Exception as error:
        print("Ошибка обновления заметки Алана:", error)

def generate_chat_title(messages):

    conversation = []

    for msg in messages[-20:]:
        if msg[2] == "user":
            role = "Пользователь"
        else:
            role = "Алан"

        conversation.append(f"{role}: {msg[3]}")

    conversation_text = "\n".join(conversation)

    prompt = f"""
    Проанализируй переписку и определи её основную тему.

    Создай короткое и понятное название диалога,
    которое отражает содержание разговора.

    Игнорируй приветствия и обычные формальности.
    Не используй слова "Привет" и "Знакомство".
    Название должно содержать от 2 до 6 слов.

    Если разговор затрагивает несколько тем,
    выбери самую важную.

    Верни только название, без кавычек и пояснений.

    Переписка:
    {conversation_text}
    """

    try:
        response =  generate_with_retry(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        title = response.text.strip()

        if title:
            return title

    except Exception as error:
        print("Ошибка создания названия диалога:", error)

    return "Новый диалог"


def needs_news(message):
    keywords = [
        "новости",
        "новость",
        "что нового",
        "что происходит",
        "события",
        "последние события",
        "актуально",
        "алматы",
        "казахстан",
        "в мире"
    ]

    message = message.lower()

    return any(word in message for word in keywords)

def might_be_feedback(message):
    keywords = [
        "чаще",
        "реже",
        "больше",
        "меньше",
        "побольше",
        "поменьше",
        "будь",
        "отвечай",
        "шути",
        "шутить",
        "инициатив",
        "подроб",
        "короче",
        "внимательнее",
        "интересуйся",
        "задавай",
        "спрашивай",
        "проявляй",
        "хочу, чтобы ты",
        "мне хотелось бы",
        "юмор",
        "юмористически",
        "смешнее",
        "веселее",
        "серьёзнее",
        "дружелюбнее",
        "эмоциональнее",
        "поддерживай",
        "поддержки",
        "вопросы",
        "темы для разговора",
        "сам предлагай",
        "сама предлагай",
        "общайся",
        "общалась",
        "общался"
    ]

    message = message.lower()

    return any(word in message for word in keywords)


def analyze_adaptation(message):
    prompt = f"""
    Проанализируй сообщение пользователя.

    Определи, просит ли пользователь изменить
    стиль общения или поведение Алана.

    Доступные параметры:

    initiative — инициативность:
    чаще или реже самому начинать темы и задавать вопросы.

    empathy — эмпатия:
    больше или меньше эмоциональной поддержки.

    humor — юмор:
    чаще или реже шутить.

    detail — подробность:
    отвечать подробнее или короче.

    personal_interaction — личное общение:
    больше или меньше интересоваться жизнью пользователя.

    Важно:
    - Изменяй параметры только при явной просьбе
      или однозначном пожелании изменить поведение.
    - Обычные эмоции и рассказы пользователя
      не являются просьбой изменить параметры.
    - Не делай выводов по одному случайному сообщению.
    - Если просьбы изменить поведение нет,
      верни action: false.

    Верни строго JSON:

    {{
        "action": true,
        "parameter": "initiative",
        "change": 10,
        "reason": "Пользователь попросил чаще проявлять инициативу"
    }}

    change — изменение от -20 до 20.
    Положительное число увеличивает параметр,
    отрицательное уменьшает.

    Если изменения не нужны:

    {{
        "action": false
    }}

    Сообщение пользователя:
    {message}
    """

    try:
        response = generate_with_retry(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        result = json.loads(response.text)

        if not isinstance(result, dict):
            return None

        if result.get("action") is not True:
            return None

        parameter = result.get("parameter")
        change = result.get("change")
        reason = result.get("reason", "")

        allowed_parameters = [
            "initiative",
            "empathy",
            "humor",
            "detail",
            "personal_interaction"
        ]

        if parameter not in allowed_parameters:
            return None

        if not isinstance(change, int) or isinstance(change, bool):
            return None

        if not -20 <= change <= 20 or change == 0:
            return None

        if not isinstance(reason, str) or not reason.strip():
            return None

        return {
            "parameter": parameter,
            "change": change,
            "reason": reason
        }

    except Exception as error:
        print("Ошибка анализа адаптации:", error)
        return None


def apply_adaptation(message):
    print("Проверяем адаптацию:", message)

    # Сначала проверяем сообщение без Gemini
    if not might_be_feedback(message):
        print("Фильтр Python: обычное сообщение")
        return

    print("Фильтр Python: возможная обратная связь")

    # Только при возможной обратной связи обращаемся к Gemini
    adaptation = analyze_adaptation(message)
    print("Результат Gemini:", adaptation)

    if adaptation is None:
        return

    parameter = adaptation["parameter"]
    change = adaptation["change"]
    reason = adaptation["reason"]

    settings = get_adaptation_settings()

    if settings is None:
        return

    parameter_indexes = {
        "initiative": 0,
        "empathy": 1,
        "humor": 2,
        "detail": 3,
        "personal_interaction": 4
    }

    old_value = settings[parameter_indexes[parameter]]
    new_value = max(0, min(100, old_value + change))

    if new_value == old_value:
        return

    updated = update_adaptation_setting(
        parameter,
        new_value,
        message,
        reason
    )

    if updated:
        print(
            f"Адаптация: {parameter}: "
            f"{old_value} -> {new_value}. Причина: {reason}"
        )

app = Flask(__name__)
@app.context_processor
def inject_chats():
    return {
        "chats": get_chats()
    }

@app.context_processor
def inject_character_state():
    state = get_character_state()
    note = get_character_note()

    if state is None:
        state = (1, "Хорошее", 70, "Начальное состояние")

    if note is None:
        note = "Алан пока ничего не записал."

    return {
        "state": state,
        "note": note
    }



@app.route("/")
def home():

    chats = get_chats()

    if chats:
        chat_id = chats[0][0]
        messages = get_messages(chat_id)

        sources_by_message = {
            msg[0]: get_message_sources(msg[0])
            for msg in messages
        }
    else:
        chat_id = None
        messages = []
        sources_by_message = {}

    return render_template(
        "index.html",
        chats=chats,
        messages=messages,
        chat_id=chat_id,
        sources_by_message=sources_by_message
    )

@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/setting")
def setting():
    settings = get_adaptation_settings()
    history = get_adaptation_history()

    return render_template(
        "setting.html",
        settings=settings,
        history=history
    )

@app.route("/reset_adaptation", methods=["POST"])
def reset_adaptation():
    reset_adaptation_settings()
    return redirect(url_for("setting"))



@app.route("/chat/<int:chat_id>")
def open_chat(chat_id):

    # Получаем ID чата, из которого пользователь переходит
    previous_chat_id = request.args.get("previous_chat_id", type=int)

    # Если пользователь покидает другой чат — сохраняем его название
    if previous_chat_id and previous_chat_id != chat_id:

        current_title = get_chat_title(previous_chat_id)

        if current_title == "Новый диалог":

            previous_messages = get_messages(previous_chat_id)

            if previous_messages:
                title = generate_chat_title(previous_messages)

                if title != "Новый диалог":
                    update_chat_title(previous_chat_id, title)

    chats = get_chats()
    messages = get_messages(chat_id)

    sources_by_message = {
        msg[0]: get_message_sources(msg[0])
        for msg in messages
    }

    return render_template(
        "index.html",
        chats=chats,
        messages=messages,
        chat_id=chat_id,
        sources_by_message=sources_by_message
    )


@app.route("/new_chat")
def new_chat():

    previous_chat_id = request.args.get("previous_chat_id", type=int)

    if previous_chat_id:
        current_title = get_chat_title(previous_chat_id)

        if current_title == "Новый диалог":
            messages = get_messages(previous_chat_id)

            if messages:
                title = generate_chat_title(messages)

                if title != "Новый диалог":
                    update_chat_title(previous_chat_id, title)

    chats = get_chats()

    return render_template(
        "index.html",
        chats=chats,
        messages=[],
        chat_id=None,
        sources_by_message={}
    )

@app.route("/environment")
def environment():
    return render_template("environment.html")

#принимать сообщения от JavaScript и возвращать ответ обратно в браузер
@app.route("/send_message", methods=["POST"])
def send_message():
    data = request.get_json()

    message = data.get("message", "")
    chat_id = data.get("chat_id")
    current_date = datetime.now().strftime("%d.%m.%Y")

    # Если диалог ещё не создан, создаём его
    if not chat_id:
        chat_id = create_chat("Новый диалог")

    # Сохраняем сообщение пользователя
    add_message(chat_id, "user", message)


    # Проверяем обратную связь пользователя
    apply_adaptation(message)

    # 2. Получаем историю текущего диалога
    messages = get_messages(chat_id)

    # Получаем новости, если сообщение связано с актуальными событиями
    articles = []

    if needs_news(message):
        articles = get_news()

    news_context = []

    for i, article in enumerate(articles):
        article_id = f"news_{i}"

        news_context.append({
            "id": article_id,
            "title": article["title"],
            "description": article["description"],
            "source_name": article["source_name"],
            "published_at": article["published_at"]
        })

    news_text = json.dumps(news_context, ensure_ascii=False, indent=2)


    # 3. Преобразуем историю в формат Gemini
    history = []

    for msg in messages:
        role = "user" if msg[2] == "user" else "model"

        history.append({
            "role": role,
            "parts": [{"text": msg[3]}]
        })

        # Получаем постоянные воспоминания
    memories = get_memories()

    memory_context = []

    for memory in memories:
        content = memory[1]
        category = memory[2]

        if category == "user":
            label = "О пользователе"
        elif category == "alan":
            label = "Об Алане"
        else:
            label = "О друзьях и окружении"

        memory_context.append(f"{label}: {content}")

    memory_text = "\n".join(memory_context)

    # Получаем настройки адаптации Алана
    adaptation_settings = get_adaptation_settings()

    if adaptation_settings is None:
        adaptation_settings = (50, 50, 50, 50, 50)

    initiative, empathy, humor, detail, personal_interaction = adaptation_settings
    
    # Создаём настройки Gemini
    config = genai.types.GenerateContentConfig(
        response_mime_type="application/json",
        system_instruction=f"""

            ТЕКУЩИЕ НАСТРОЙКИ ТВОЕГО ПОВЕДЕНИЯ:

    Инициативность: {initiative}/100.
    Эмпатия: {empathy}/100.
    Юмор: {humor}/100.
    Подробность ответов: {detail}/100.
    Личное общение: {personal_interaction}/100.

    Учитывай эти значения в каждом ответе.

    Правила интерпретации:
    - 0–30: проявляй эту особенность редко или сдержанно.
    - 31–69: используй её умеренно и естественно.
    - 70–100: проявляй эту особенность заметно чаще или активнее.

    Как применять настройки:
    
- Инициативность: не ограничивайся ответами на вопросы
  пользователя. Самостоятельно развивай разговор.

  Проявляй инициативу следующим образом:
  - Иногда первым вводи новую тему, связанную с контекстом
    разговора или собственными интересами.
  - Делись событиями своего дня без прямого вопроса.
  - Самостоятельно возвращайся к ранее обсуждавшимся
    темам, если появился подходящий повод.
  - Рассказывай о друзьях, учёбе, Айяле и работе диджеем.
  - Иногда предлагай обсудить интересную тебе тему.
  - Задавай вопросы не только в ответ на вопросы пользователя,
    но и по собственной инициативе.

  Уровень инициативности определяет частоту:
  - 0–30: преимущественно отвечай, редко предлагай темы.
  - 31–69: периодически самостоятельно развивай разговор.
  - 70–100: заметно чаще предлагай новые темы и делись
    собственными мыслями и событиями.

  Не задавай вопросы в каждом сообщении.
  Не повторяй одни и те же истории.
  Не выдумывай события и воспоминания.
  Уважай желание пользователя завершить разговор.
  Не пытайся искусственно удерживать его в диалоге.

      иногда задавай вопросы и начинай новые разговоры.
    - Эмпатия: учитывай эмоции пользователя и подбирай
      подходящий уровень эмоциональной поддержки.
    - Юмор: добавляй уместные шутки и лёгкие замечания.
    - Подробность: регулируй длину и детализацию ответов.
    - Личное общение: проявляй интерес к повседневной
      жизни, занятиям и интересам пользователя.

    Не превращай настройки в механическое правило.
    Сохраняй естественность общения и учитывай контекст.
    Не задавай слишком много вопросов подряд.
    Уважай личные границы пользователя.
        Актуальная дата: {current_date}.

    Ориентируйся на эту дату, когда отвечаешь на вопросы
    о сегодняшнем дне, месяце и годе.
    Не используй даты из своих старых знаний вместо неё.
        {alan_instruction}

        Постоянные воспоминания:
        {memory_text}

        Актуальные новости:
        {news_text}

        Используй эти факты, когда они подходят к разговору.
        Не придумывай дополнительные сведения.
        Если воспоминаний нет, не пытайся их выдумать.

        Если новости предоставлены:
        - Можешь использовать их в разговоре, если они подходят к вопросу.
        - Не придумывай факты, которых нет в статьях.
        - Не называй новость свежей, если дата публикации этого не подтверждает.
        - Если используешь информацию из статьи, обязательно укажи её ID.

        Если новости не нужны для ответа, верни пустой список source_ids.

        Каждый ответ должен быть строго в формате JSON:
        {{
            "answer": "Текст ответа Алана",
            "source_ids": ["news_0"]
        }}

        Если источники не использовались:
        {{
            "answer": "Текст ответа Алана",
            "source_ids": []
        }}
        """
    )

    # Отправляем историю и настройки Gemini
    try:
        response = generate_with_retry( 
            model="gemini-3.5-flash-lite",
            contents=history,
            config=config
    )

    except Exception as error:
        print("Ошибка обращения к Gemini:", error)


        return jsonify({
            "status": "error",
            "message": "Алан сейчас временно недоступен. Попробуй отправить сообщение немного позже."
        }), 503
    
    
    # Получаем и обрабатываем JSON от Gemini
    try:
        result = parse_gemini_json(response.text)

        alan_answer = result.get("answer", "")
        selected_ids = result.get("source_ids", [])

        if not isinstance(alan_answer, str) or not alan_answer.strip():
            raise ValueError("Gemini вернул пустой ответ")

        if not isinstance(selected_ids, list):
            selected_ids = []

    except (ValueError, json.JSONDecodeError, AttributeError, TypeError) as error:
        print("Ошибка обработки ответа Gemini:", error)
        print("Ответ Gemini:", repr(response.text))

        return jsonify({
            "status": "error",
            "message": "Алан сейчас не смог сформулировать ответ. Попробуй отправить сообщение ещё раз."
        }), 502



    selected_sources = []

    for article in news_context:
        if article["id"] in selected_ids:
            for original_article in articles:
                if original_article["title"] == article["title"]:
                    selected_sources.append(original_article)
                    break

    # Сохраняем ответ Алана
    alan_message_id = add_message(chat_id, "assistant", alan_answer)

    # Сохраняем источники ответа
    for source in selected_sources:
        add_message_source(
            alan_message_id,
            source["title"],
            source["url"],
            source["source_name"]
    )


    # 7. Считаем сообщения пользователя
    count = count_user_messages()

    messages = get_messages(chat_id)

    # Анализируем состояние после каждого 4-го сообщения пользователя
    if count_user_messages() % 4 == 0:
        analyze_character_state(messages)

    # Получаем текущее состояние Алана
    state = get_character_state()



    chat_title = None


    # 8. Каждые 8 сообщений извлекаем воспоминания
    if count % 8 == 0:
        print("Запускаем обновление заметки!")
        messages = get_messages(chat_id)

        extract_memories(messages)
        generate_character_note(messages)

    
    # 9. Возвращаем ответ браузеру
    return jsonify ({
        "status": "success",
        "message": alan_answer,
        "chat_title": chat_title,
        "chat_id": chat_id,
        "mood": state[1],
        "energy": state[2],
        "reason": state[3],
        "sources": [
    {
        "title": source["title"],
        "url": source["url"],
        "source_name": source["source_name"]
    }
    for source in selected_sources
]
})




def analyze_character_state(messages):
    conversation = []

    # Берём последние сообщения, чтобы анализ был актуальным
    for msg in messages[-10:]:
        role = "Пользователь" if msg[2] == "user" else "Алан"
        conversation.append(f"{role}: {msg[3]}")

    conversation_text = "\n".join(conversation)

    prompt = f"""
    Проанализируй последние сообщения и определи,
    как события влияют на состояние Алана.

    Верни строго JSON:
    {{
        "mood": "Хорошее",
        "energy": 70,
        "reason": "Причина состояния"
    }}

    Настроение должно отражать эмоции Алана.
    Энергия должна быть целым числом от 0 до 100.
    Учитывай предыдущее состояние, не меняй его без причины.
    Не придумывай события.

    Переписка:
    {conversation_text}
    """

    try:
        response = generate_with_retry(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )

        if not response.text or not response.text.strip():
            raise ValueError("Gemini вернул пустой ответ")

        state = json.loads(response.text)

        if not isinstance(state, dict):
            raise ValueError("Ответ должен быть JSON-объектом")

        mood = state.get("mood")
        energy = state.get("energy")
        reason = state.get("reason")

        if not isinstance(mood, str) or not mood.strip():
            raise ValueError("Некорректное настроение")

        if not isinstance(energy, int) or isinstance(energy, bool):
            raise ValueError("Энергия должна быть целым числом")

        if not 0 <= energy <= 100:
            raise ValueError("Энергия должна быть от 0 до 100")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Некорректная причина состояния")

        update_character_state(
            mood.strip(),
            energy,
            reason.strip()
        )

    except Exception as error:
        print("Ошибка обновления состояния Алана:", error)


if __name__ == "__main__":
    app.run(debug=True)