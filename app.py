from flask import Flask,render_template,url_for, request, jsonify,redirect
from dotenv import load_dotenv
from google import genai
from datetime import datetime
from news import get_news
from database import create_chat, get_chats, add_message, get_messages,add_memory, get_memories, count_user_messages,update_chat_title,get_character_state, update_character_state,get_character_note, update_character_note,add_message_source, get_message_sources
import os
import json

load_dotenv() #чтобы Python прочитал файл .env

api_key = os.getenv("GEMINI_API_KEY")
client=genai.Client(api_key=api_key)
import time


def generate_with_retry(**kwargs):
    for attempt in range(3):
        try:
            return client.models.generate_content(**kwargs)

        except Exception as error:
            if attempt == 2:
                raise

            print(f"Ошибка Gemini, попытка {attempt + 1}: {error}")

            time.sleep(2 ** (attempt + 1))
#чтобы Python самостоятельно открывал alan_instruction.txt и забирал оттуда весь текст,
with open("alan_instruction.txt", "r", encoding="utf-8") as file:
    alan_instruction = file.read()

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

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    try:
        memories = json.loads(response.text)

        for memory in memories:
            content = memory.get("content")
            category = memory.get("category")

            if content and category in ["user", "alan", "friends"]:
                add_memory(content, category)

    except (json.JSONDecodeError, AttributeError):
        print("Не удалось обработать воспоминания Gemini")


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
        response = client.models.generate_content(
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
        response = client.models.generate_content(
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


app = Flask(__name__)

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


@app.route("/chat/<int:chat_id>")
def open_chat(chat_id):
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

    print("Предыдущий ID:", previous_chat_id)

    if previous_chat_id:
        messages = get_messages(previous_chat_id)

        print("Количество сообщений:", len(messages))

        if messages:
            title = generate_chat_title(messages)

            print("Сгенерированное название:", title)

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

    # Создаём настройки Gemini
    config = genai.types.GenerateContentConfig(
        system_instruction=f"""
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

   # Получаем JSON от Gemini
    # Получаем JSON от Gemini
    try:
        result_text = response.text.strip()

        # Убираем Markdown-обёртку, если Gemini её добавил
        if result_text.startswith("```"):
            result_text = result_text.replace("```json", "", 1)
            result_text = result_text.replace("```", "").strip()

        try:
            result = json.loads(result_text)

            alan_answer = result["answer"]
            selected_ids = result.get("source_ids", [])

        except json.JSONDecodeError:
            # Если Gemini вернул обычный текст
            alan_answer = result_text
            selected_ids = []

    except (json.JSONDecodeError, KeyError, TypeError) as e:
        print("Ошибка обработки ответа Gemini:", e)
        print("Ответ Gemini:", response.text)
        raise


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
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        result = response.text.strip()

        # Убираем Markdown-разметку
        if result.startswith("```"):
            result = result.replace("```json", "")
            result = result.replace("```", "").strip()

        state = json.loads(result)

        mood = state["mood"]
        energy = int(state["energy"])
        reason = state["reason"]

        if not isinstance(mood, str) or not mood.strip():
            return

        if not 0 <= energy <= 100:
            return

        if not isinstance(reason, str):
            return

        update_character_state(mood, energy, reason)

    except Exception as error:
        print("Ошибка обновления состояния Алана:", error)

if __name__ == "__main__":
    app.run(debug=True)