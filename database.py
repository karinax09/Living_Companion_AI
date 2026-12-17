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
    cur = con.cursor()

    cur.execute("""
        UPDATE chats
        SET title = ?
        WHERE id = ?
    """, (title, chat_id))

    con.commit()
    con.close()

# функция для получения списка всех диалогов из базы данных
def get_chats():
    con = sqlite3.connect('alan.db')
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
    cur = con.cursor()

    cur.execute("""
        SELECT * FROM memories
        ORDER BY id ASC
    """)

    memories = cur.fetchall()

    con.close()

    return memories


#считать сообщения пользователя в конкретном диалоге
def count_user_messages(chat_id):
    con = sqlite3.connect('alan.db')
    cur = con.cursor()

    cur.execute("""
        SELECT COUNT(*) FROM messages
        WHERE chat_id = ? AND role = 'user'
    """, (chat_id,))

    count = cur.fetchone()[0]

    con.close()

    return count

# Получение текущего состояния Алана
def get_character_state():
    con = sqlite3.connect('alan.db')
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


# Обновление состояния Алана
def update_character_note(note):
    con = sqlite3.connect('alan.db')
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
    cur = con.cursor()

    cur.execute("""
        SELECT title, url, source_name
        FROM message_sources
        WHERE message_id = ?
    """, (message_id,))

    sources = cur.fetchall()

    con.close()

    return sources

con.commit()
con.close()