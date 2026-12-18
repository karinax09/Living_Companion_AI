import sqlite3

con = sqlite3.connect('alan.db')
cur = con.cursor()

cur.execute("""CREATE TABLE IF NOT EXISTS chats(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
""")

cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER,
        role TEXT,
        content TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (chat_id) REFERENCES chats (id)
    )
""")

cur.execute("""
    CREATE TABLE IF NOT EXISTS message_sources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        url TEXT NOT NULL,
        source_name TEXT,
        FOREIGN KEY (message_id) REFERENCES messages(id)
    )
""")

cur.execute("""CREATE TABLE IF NOT EXISTS memories(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT
        )
""")


cur.execute("""CREATE TABLE IF NOT EXISTS character_state(
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    mood TEXT,
                    energy INTEGER ,
                    reason TEXT
    )
""")

cur.execute("""
    INSERT OR IGNORE INTO character_state
    (id, mood, energy, reason)
    VALUES (1, 'Хорошее', 70, 'Начальное состояние')
""")

con.commit()

# cur.execute("""
#     INSERT INTO chats (title)
#     VALUES(?)
# """,('Новый диалог',))



# cur.execute(
#     "SELECT * FROM messages WHERE chat_id = ? ORDER BY id ASC",
#     (2,)
# )

# print(cur.fetchall())

# cur.execute("""
#     INSERT INTO messages (chat_id, role, content)
#     VALUES (?, ?, ?)
# """, (chat_id, 'user', 'Привет!'))

#сохраняет сообщение в базе данных
def add_message(chat_id, role, content):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        INSERT INTO messages (chat_id, role, content)
        VALUES (?, ?, ?)
    """, (chat_id, role, content))

    message_id = cur.lastrowid

    con.commit()
    con.close()

    return message_id


#получает сообщения из выбранного чата
def get_messages(chat_id):
    con=sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur=con.cursor()

    cur.execute("""
        SELECT * FROM messages
        WHERE chat_id=?
        ORDER BY id ASC
    """,(chat_id,))

    messages=cur.fetchall()

    con.close()

    return messages


# функция для создания нвого диалога и полчучения его ID
def create_chat(title):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        INSERT INTO chats (title)
        VALUES (?)
    """, (title,))

    chat_id = cur.lastrowid

    con.commit()
    con.close()

    return chat_id


# Обновляет название существующего диалога
def update_chat_title(chat_id, title):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        UPDATE chats
        SET title = ?
        WHERE id = ?
    """, (title, chat_id))

    con.commit()
    con.close()


def get_chat_title(chat_id):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT title FROM chats
        WHERE id = ?
    """, (chat_id,))

    result = cur.fetchone()

    con.close()

    return result[0] if result else None

# функция для получения списка всех диалогов из базы данных
def get_chats():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT * FROM chats
        ORDER BY id DESC
    """)

    chats = cur.fetchall()

    con.close()

    return chats

def add_memory(content,category):
    con=sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur=con.cursor()

    cur.execute("""
        INSERT INTO memories (content,category)
        VALUES(?,?)""",
        (content,category))
    con.commit()
    con.close()

#Получать все сохранённые воспоминания
def get_memories():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT * FROM memories
        ORDER BY id ASC
    """)

    memories = cur.fetchall()

    con.close()

    return memories


#считать сообщения пользователя в конкретном диалоге
def count_user_messages():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT COUNT(*) FROM messages
        WHERE role = 'user'
    """)

    count = cur.fetchone()[0]

    con.close()

    return count

# Получение текущего состояния Алана
def get_character_state():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT * FROM character_state
        WHERE id = 1
    """)

    state = cur.fetchone()

    con.close()
    return state

cur.execute("""
    CREATE TABLE IF NOT EXISTS character_daily_note (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        note TEXT
    )
""")

cur.execute("""
    INSERT OR IGNORE INTO character_daily_note
    (id, note)
    VALUES (1, 'Сегодня Алан занят учёбой и делами в университете.')
""")

# Настройки адаптации Алана
cur.execute("""
    CREATE TABLE IF NOT EXISTS adaptation_settings (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        initiative INTEGER DEFAULT 50,
        empathy INTEGER DEFAULT 50,
        humor INTEGER DEFAULT 50,
        detail INTEGER DEFAULT 50,
        personal_interaction INTEGER DEFAULT 50
    )
""")

# Начальные значения параметров
cur.execute("""
    INSERT OR IGNORE INTO adaptation_settings
    (id, initiative, empathy, humor, detail, personal_interaction)
    VALUES (1, 50, 50, 50, 50, 50)
""")

# История адаптации
cur.execute("""
    CREATE TABLE IF NOT EXISTS adaptation_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_message TEXT,
        parameter TEXT,
        old_value INTEGER,
        new_value INTEGER,
        reason TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

con.commit()

# Обновление состояния Алана
def update_character_note(note):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        UPDATE character_daily_note
        SET note = ?
        WHERE id = 1
    """, (note,))

    con.commit()
    con.close()

#Создаёт новую заметку о жизни Алана
def get_character_note():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT note FROM character_daily_note
        WHERE id = 1
    """)

    note = cur.fetchone()

    con.close()

    return note[0] if note else None


# Обновление состояния Алана
def update_character_state(mood, energy, reason):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        UPDATE character_state
        SET mood = ?, energy = ?, reason = ?
        WHERE id = 1
    """, (mood, energy, reason))

    con.commit()
    con.close()

#Сохранение источника:
def add_message_source(message_id, title, url, source_name):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        INSERT INTO message_sources
        (message_id, title, url, source_name)
        VALUES (?, ?, ?, ?)
    """, (message_id, title, url, source_name))

    con.commit()
    con.close()

#Получение источников сообщения:
def get_message_sources(message_id):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT title, url, source_name
        FROM message_sources
        WHERE message_id = ?
    """, (message_id,))

    sources = cur.fetchall()

    con.close()

    return sources

# Получение параметров адаптации
def get_adaptation_settings():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT initiative, empathy, humor, detail, personal_interaction
        FROM adaptation_settings
        WHERE id = 1
    """)

    settings = cur.fetchone()

    con.close()

    return settings

# Изменение одного параметра адаптации
def update_adaptation_setting(parameter, new_value, user_message, reason):
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    allowed_parameters = [
        'initiative',
        'empathy',
        'humor',
        'detail',
        'personal_interaction'
    ]

    if parameter not in allowed_parameters:
        con.close()
        return False

    new_value = max(0, min(100, int(new_value)))

    cur.execute(
        f"SELECT {parameter} FROM adaptation_settings WHERE id = 1"
    )

    result = cur.fetchone()

    if result is None:
        con.close()
        return False

    old_value = result[0]

    if old_value == new_value:
        con.close()
        return False

    cur.execute(
        f"UPDATE adaptation_settings SET {parameter} = ? WHERE id = 1",
        (new_value,)
    )

    cur.execute("""
        INSERT INTO adaptation_history
        (user_message, parameter, old_value, new_value, reason)
        VALUES (?, ?, ?, ?, ?)
    """, (user_message, parameter, old_value, new_value, reason))

    con.commit()
    con.close()

    return True

# Получение истории адаптации
def get_adaptation_history():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    cur.execute("""
        SELECT user_message, parameter, old_value,
               new_value, reason, created_at
        FROM adaptation_history
        ORDER BY id DESC
    """)

    history = cur.fetchall()

    con.close()

    return history


# Сброс параметров адаптации

# Сброс параметров адаптации
def reset_adaptation_settings():
    con = sqlite3.connect('alan.db')
    con.execute("PRAGMA foreign_keys = ON")
    cur = con.cursor()

    parameters = [
        'initiative',
        'empathy',
        'humor',
        'detail',
        'personal_interaction'
    ]

    # Получаем текущие значения
    cur.execute("""
        SELECT initiative, empathy, humor, detail, personal_interaction
        FROM adaptation_settings
        WHERE id = 1
    """)

    old_values = cur.fetchone()

    if old_values is None:
        con.close()
        return

    # Сбрасываем все параметры
    cur.execute("""
        UPDATE adaptation_settings
        SET initiative = 50,
            empathy = 50,
            humor = 50,
            detail = 50,
            personal_interaction = 50
        WHERE id = 1
    """)

    # Обновляем последнюю запись каждого параметра
    for parameter in parameters:

        cur.execute("""
            UPDATE adaptation_history
            SET user_message = 'Сброс настроек'
            WHERE id = (
                SELECT id
                FROM adaptation_history
                WHERE parameter = ?
                ORDER BY id DESC
                LIMIT 1
            )
        """, (parameter,))

    con.commit()
    con.close()

if __name__ == "__main__":
    print("Текущие настройки Алана:")
    print(get_adaptation_settings())

    print("\nИстория адаптации:")
    for item in get_adaptation_history():
        print(item)

con.commit()
con.close()