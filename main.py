from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import mysql.connector
import redis
import pika
import json
import docx
import io
import uuid
import time

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db_config = {
    "host": "proje_mysql",
    "port": 3306,
    "user": "root",
    "password": "rootpassword",
    "database": "admin_panel"
}

redis_client = redis.Redis(host='proje_redis', port=6379, db=0, decode_responses=True)

class GroupSetup(BaseModel):
    group_id: int
    features: dict

class ChatRequest(BaseModel):
    message: str
    group_id: str

class LoginRequest(BaseModel):
    username: str
    password: str

def get_db_connection():
    return mysql.connector.connect(**db_config)

@app.on_event("startup")
def startup_db_setup():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(50) NOT NULL,
                role_id VARCHAR(50) NOT NULL
            )
        """)
        
        cursor.execute("SELECT * FROM users WHERE username = 'admin'")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (username, password, role_id) VALUES ('admin', 'admin123', 'supervisor')")
            
        cursor.execute("SELECT * FROM users WHERE username = 'ogrenci'")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (username, password, role_id) VALUES ('ogrenci', 'ogrenci123', '1')")
            
        cursor.execute("SELECT * FROM users WHERE username = 'okul'")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (username, password, role_id) VALUES ('okul', 'okul123', '2')")
            
        cursor.execute("SELECT * FROM users WHERE username = 'isletme'")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (username, password, role_id) VALUES ('isletme', 'isletme123', '3')")
            
        conn.commit()
        cursor.close()
        conn.close()
    except Exception:
        pass

@app.post("/api/auth/login")
def login_user(req: LoginRequest):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (req.username, req.password))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user:
            send_to_queue({"action": "user_login", "username": user["username"], "status": "success"})
            return {"status": "success", "username": user["username"], "role_id": user["role_id"]}
        else:
            raise HTTPException(status_code=401, detail="Hatalı kullanıcı adı veya şifre!")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def send_to_queue(message: dict):
    connection = pika.BlockingConnection(pika.ConnectionParameters('proje_rabbitmq'))
    channel = connection.channel()
    result = channel.queue_declare(queue='', exclusive=True)
    callback_queue = result.method.queue

    response_data = None
    corr_id = str(uuid.uuid4())

    def on_response(ch, method, props, body):
        nonlocal response_data
        if corr_id == props.correlation_id:
            response_data = json.loads(body)

    channel.basic_consume(
        queue=callback_queue,
        on_message_callback=on_response,
        auto_ack=True)

    channel.basic_publish(
        exchange='',
        routing_key='yeni_log_kuyrugu',
        properties=pika.BasicProperties(
            reply_to=callback_queue,
            correlation_id=corr_id,
        ),
        body=json.dumps(message))

    start_time = time.time()
    while response_data is None:
        connection.process_data_events(time_limit=1)
        if time.time() - start_time > 5:
            response_data = {"status": "error", "info": "RabbitMQ Consumer: Islem zaman asimina ugradi."}
            break
            
    connection.close()
    return response_data

def get_system_context():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT group_id, data FROM group_configs ORDER BY id DESC LIMIT 5")
        records = cursor.fetchall()
        cursor.close()
        conn.close()
        return records
    except:
        return []

def process_with_rag(prompt_text: str):
    context_data = get_system_context()
    context_str = json.dumps(context_data)
    rag_prompt = f"SISTEM BAGLAMI: {context_str} | KULLANICI METNI: {prompt_text}"
    response = f"RAG Analizi Tamamlandi. Metin, sistem ayarlari referans alinarak islendi."
    return {"rag_prompt": rag_prompt, "analysis": response}

def process_word_to_html(file_bytes: bytes):
    doc = docx.Document(io.BytesIO(file_bytes))
    html_content = "<div>\n"
    for para in doc.paragraphs:
        if para.text.strip():
            html_content += f"  <p>{para.text}</p>\n"
    html_content += "</div>"
    return html_content

@app.post("/api/admin/setup")
def setup_group(setup_data: GroupSetup):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS group_configs (id INT AUTO_INCREMENT PRIMARY KEY, group_id INT, data JSON)")
        query = "INSERT INTO group_configs (group_id, data) VALUES (%s, %s)"
        cursor.execute(query, (setup_data.group_id, json.dumps(setup_data.features)))
        conn.commit()
        record_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        redis_key = f"group_config:{setup_data.group_id}"
        redis_client.setex(redis_key, 3600, json.dumps(setup_data.features))
        
        rpc_response = send_to_queue({"action": "config_update", "group_id": setup_data.group_id, "status": "success"})
        return {"status": "success", "record_id": record_id, "cached": True, "rpc_feedback": rpc_response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/config/{group_id}")
def get_group_config(group_id: int):
    redis_key = f"group_config:{group_id}"
    cached_data = redis_client.get(redis_key)
    
    if cached_data:
        return {"group_id": group_id, "data": json.loads(cached_data), "source": "redis_cache"}
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT data FROM group_configs WHERE group_id = %s ORDER BY id DESC LIMIT 1", (group_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if result:
            config_data = result['data']
            if isinstance(config_data, str):
                config_data = json.loads(config_data)
            redis_client.setex(redis_key, 3600, json.dumps(config_data))
            return {"group_id": group_id, "data": config_data, "source": "mysql_database"}
        else:
            raise HTTPException(status_code=404, detail="Konfigurasyon bulunamadi.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ai/analyze-txt")
def analyze_txt_file(file: UploadFile = File(...), group_id: str = Form("supervisor")):
    if not file.filename.endswith('.txt'):
        raise HTTPException(status_code=400, detail="Sadece .txt dosyalari desteklenmektedir.")
    
    if group_id != "supervisor":
        try:
            config_resp = get_group_config(int(group_id))
            has_permission = config_resp.get("data", {}).get("files", {}).get("txt", False)
            if not has_permission:
                raise HTTPException(status_code=403, detail="Metin (.txt) yukleme yetkiniz yok!")
        except HTTPException as he:
            raise he
        except:
            pass

    try:
        contents = file.file.read()
        text_content = contents.decode('utf-8')
        rag_result = process_with_rag(text_content)
        rpc_response = send_to_queue({"action": "ai_rag_analysis", "filename": file.filename, "status": "success"})
        return {"filename": file.filename, "original_text": text_content, "rag_data": rag_result, "rpc_feedback": rpc_response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ai/convert-word-to-html")
def convert_word_to_html(file: UploadFile = File(...), group_id: str = Form("supervisor")):
    if not file.filename.endswith('.docx'):
        raise HTTPException(status_code=400, detail="Sadece .docx dosyalari desteklenmektedir.")
    
    if group_id != "supervisor":
        try:
            config_resp = get_group_config(int(group_id))
            has_permission = config_resp.get("data", {}).get("files", {}).get("docs", False)
            if not has_permission:
                raise HTTPException(status_code=403, detail="Word (.docx) yukleme yetkiniz yok! Supervisor'dan izin isteyin.")
        except HTTPException as he:
            raise he
        except:
            raise HTTPException(status_code=500, detail="Yetki kontrolunde hata olustu. Grup yapilandirilmamis olabilir.")

    try:
        contents = file.file.read()
        html_output = process_word_to_html(contents)
        rpc_response = send_to_queue({"action": "word_to_html_conversion", "filename": file.filename, "status": "success"})
        return {"filename": file.filename, "html_content": html_output, "rpc_feedback": rpc_response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ai/chat")
def ai_chat_endpoint(request: ChatRequest):
    try:
        rag_result = process_with_rag(request.message)
        send_to_queue({"action": "ai_chat", "message": request.message, "status": "success"})
        return {"reply": rag_result["analysis"], "rag_prompt": rag_result["rag_prompt"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))