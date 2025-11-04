from fastapi import FastAPI, Request, Depends, HTTPException, status, Form, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from passlib.context import CryptContext
import uvicorn
from typing import List, Dict
import asyncio
from datetime import datetime

# --- Pydantic 모델 정의 ---
class Token(BaseModel):
    access_token: str
    token_type: str

class User(BaseModel):
    username: str

class LedState(BaseModel):
    state: str

class ScheduleItem(BaseModel):
    time: str # "HH:MM" 형식
    action: str # "ON" or "OFF"

# --- 실시간 통신을 위한 Connection Manager (안정성 강화) ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        connections_to_remove: List[WebSocket] = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except RuntimeError as e:
                print(f"Failed to send message to a closed connection, removing it. Error: {e}")
                connections_to_remove.append(connection)
            except Exception as e:
                print(f"An unexpected error occurred during broadcast, removing connection. Error: {e}")
                connections_to_remove.append(connection)
        
        for connection in connections_to_remove:
            self.disconnect(connection)

manager = ConnectionManager()

# --- 기본 설정 및 상태 변수 ---
app = FastAPI()
led_state = "OFF"
blocked_ips = set()
schedule_list: List[Dict] = [] # 스케줄 저장소
last_checked_minute = -1

# --- 백그라운드 스케줄러 ---
async def scheduler():
    global last_checked_minute
    while True:
        now = datetime.now()
        current_minute = now.minute
        
        if current_minute != last_checked_minute:
            last_checked_minute = current_minute
            current_time_str = now.strftime("%H:%M")
            
            # print(f"Scheduler check at {current_time_str}") # 디버그 시 주석 해제
            
            for schedule in schedule_list:
                if schedule["time"] == current_time_str:
                    action = schedule["action"]
                    led_state = action
                    print(f"Time match! Broadcasting action: {action}")
                    await manager.broadcast(action)
        
        await asyncio.sleep(1)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(scheduler())


# --- CORS 미들웨어 설정 ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- IP 차단 미들웨어 ---
@app.middleware("http")
async def block_ip_middleware(request: Request, call_next):
    if request.client.host in blocked_ips:
        raise HTTPException(status_code=403, detail="Access denied: Your IP is blocked.")
    return await call_next(request)

# --- 인증 설정 ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

HASHED_PASSWORD = "$2b$12$/00MW7KIzrDnDsPy9PmHDevbXgUf9KdrhziGtMaNAldxLprUQkkr6" 

FAKE_USER_DB = {
    "admin": {
        "username": "admin", 
        "hashed_password": HASHED_PASSWORD
    }
}

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    user = FAKE_USER_DB.get(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    return User(username=user['username'])

# --- 웹소켓 엔드포인트 (안정성 강화) ---
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket)
    print(f"Client #{client_id} connected")
    try:
        await websocket.send_text(f'{{"state": "{led_state}"}}')
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        print(f"Client #{client_id} disconnected gracefully.")
    except Exception as e:
        print(f"An error occurred in websocket for client #{client_id}: {e}")
    finally:
        manager.disconnect(websocket)
        print(f"Client #{client_id} connection closed and cleaned up.")

# --- API 라우트 ---

# 1. 로그인
@app.post("/api/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = FAKE_USER_DB.get(form_data.username)
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = user['username']
    return {"access_token": access_token, "token_type": "bearer"}

# 2. LED 상태 API
@app.get("/api/led/state", response_model=LedState)
async def get_led_state():
    return {"state": led_state}

@app.post("/api/led/state", response_model=LedState)
async def set_led_state(new_state: LedState, current_user: User = Depends(get_current_user)):
    global led_state
    if new_state.state not in ["ON", "OFF"]:
        raise HTTPException(status_code=400, detail="Invalid state. Must be ON or OFF.")
    
    if led_state != new_state.state:
        led_state = new_state.state
        await manager.broadcast(f'{{"state": "{led_state}"}}')

    return {"state": led_state}

# 3. 스케줄 관련 API
@app.get("/api/schedule", response_model=List[ScheduleItem])
async def get_schedule(current_user: User = Depends(get_current_user)):
    return schedule_list

@app.post("/api/schedule", response_model=ScheduleItem)
async def add_schedule_item(item: ScheduleItem, current_user: User = Depends(get_current_user)):
    schedule_list.append(item.dict())
    schedule_list.sort(key=lambda x: x["time"])
    return item

@app.delete("/api/schedule", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule_item(item: ScheduleItem, current_user: User = Depends(get_current_user)):
    global schedule_list
    item_dict = item.dict()
    if item_dict not in schedule_list:
        raise HTTPException(status_code=404, detail="Schedule item not found")
    schedule_list = [s for s in schedule_list if s != item_dict]
    return

# 4. IP 관련 API
@app.get("/api/ip")
async def get_ip(request: Request):
    return {"ip": request.client.host}

@app.get("/api/ip/is-blocked")
async def is_ip_blocked(request: Request):
    return {"isBlocked": request.client.host in blocked_ips}

@app.post("/api/ip/block")
async def block_ip(request: Request, current_user: User = Depends(get_current_user)):
    client_ip = request.client.host
    blocked_ips.add(client_ip)
    print(f"IP blocked: {client_ip}")
    return {"message": f"IP {client_ip} has been blocked."}


# --- 서버 실행 ---
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)
