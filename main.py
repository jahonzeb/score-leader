import os
import json
from typing import Dict, List, Optional
from fastapi import FastAPI, Request, Form, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

import database as db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Score Leader Platform")

# Mount static files
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Templates
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Initialize database and seed demo data
db.init_db()

# WebSocket Manager for Real-Time Live Sync
class ConnectionManager:
    def __init__(self):
        # board_id -> List[WebSocket]
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, board_id: str, websocket: WebSocket):
        await websocket.accept()
        if board_id not in self.active_connections:
            self.active_connections[board_id] = []
        self.active_connections[board_id].append(websocket)

    def disconnect(self, board_id: str, websocket: WebSocket):
        if board_id in self.active_connections:
            if websocket in self.active_connections[board_id]:
                self.active_connections[board_id].remove(websocket)

    async def broadcast_to_board(self, board_id: str, message: dict):
        if board_id in self.active_connections:
            for connection in self.active_connections[board_id]:
                try:
                    await connection.send_text(json.dumps(message))
                except Exception:
                    pass

manager = ConnectionManager()

# --- Authentication Helpers ---

def _is_https(request: Request) -> bool:
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return forwarded_proto == "https" or request.url.scheme == "https"


def _set_session_cookie(response: RedirectResponse, request: Request, token: str) -> None:
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
        max_age=86400 * 30,
        path="/",
    )


@app.api_route("/health", methods=["GET", "HEAD"])
async def health_check():
    conn = db.get_connection()
    try:
        conn.execute("SELECT 1")
    finally:
        conn.close()
    return {"status": "ok"}


def get_current_user(request: Request) -> Optional[dict]:
    token = request.cookies.get("session_token")
    if not token:
        return None
    return db.get_user_by_session(token)

def require_auth(request: Request) -> Optional[dict]:
    user = get_current_user(request)
    if not user:
        return None
    return user

# --- Authentication Routes (Login, Register, Demo, Logout) ---

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: Optional[str] = None):
    user = get_current_user(request)
    if user:
        return RedirectResponse(url="/groups", status_code=303)
    return templates.TemplateResponse(request=request, name="login.html", context={"error": error})

@app.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    user = db.authenticate_user(username, password)
    if not user:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Неверный логин или пароль", "username": username},
            status_code=400
        )
    
    token = db.create_session(user["id"])
    response = RedirectResponse(url="/groups", status_code=303)
    _set_session_cookie(response, request, token)
    return response

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, error: Optional[str] = None):
    user = get_current_user(request)
    if user:
        return RedirectResponse(url="/groups", status_code=303)
    return templates.TemplateResponse(request=request, name="register.html", context={"error": error})

@app.post("/register")
async def register_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    full_name: str = Form("Преподаватель"),
    avatar: str = Form("👩‍🏫")
):
    if len(password) < 4:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Пароль должен содержать минимум 4 символа"},
            status_code=400
        )

    user = db.create_user(username=username, password=password, full_name=full_name, avatar=avatar)
    if not user:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Пользователь с таким логином уже существует"},
            status_code=400
        )

    token = db.create_session(user["id"])
    response = RedirectResponse(url="/groups", status_code=303)
    _set_session_cookie(response, request, token)
    return response

@app.get("/demo-login")
async def demo_login(request: Request):
    # Instant login as pre-seeded default teacher
    user = db.authenticate_user("teacher", "123456")
    if not user:
        db.seed_scoreleader_demo_data()
        user = db.authenticate_user("teacher", "123456")
        
    token = db.create_session(user["id"])
    response = RedirectResponse(url="/groups", status_code=303)
    _set_session_cookie(response, request, token)
    return response

@app.get("/logout")
async def logout(request: Request):
    token = request.cookies.get("session_token")
    if token:
        db.delete_session(token)
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(key="session_token", path="/")
    return response

# --- Protected Page Routes ---

# Screen 1: Root route - immediately prompts for login and password upon opening!
@app.get("/")
async def root_entry(request: Request):
    user = get_current_user(request)
    if user:
        return RedirectResponse(url="/groups", status_code=303)
    return RedirectResponse(url="/login", status_code=303)

@app.get("/welcome", response_class=HTMLResponse)
async def welcome_screen(request: Request):
    user = get_current_user(request)
    return templates.TemplateResponse(request=request, name="welcome.html", context={"current_user": user})

# Screen 2: Groups Dashboard ("Мои группы")
@app.get("/groups", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def groups_dashboard(request: Request):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    groups = db.get_all_boards()
    return templates.TemplateResponse(request=request, name="groups.html", context={"groups": groups, "current_user": user})

# Screen 3: Group Detail & Students Scorekeeper ("Английский A1")
@app.get("/group/{group_id}", response_class=HTMLResponse)
@app.get("/board/{group_id}", response_class=HTMLResponse)
async def group_detail(request: Request, group_id: str):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    group = db.get_board(group_id)
    if not group:
        all_b = db.get_all_boards()
        if all_b:
            return RedirectResponse(url=f"/group/{all_b[0]['id']}")
        raise HTTPException(status_code=404, detail="Group not found")
    return templates.TemplateResponse(request=request, name="group_detail.html", context={"group": group, "current_user": user})

# Screen 4: 3D Podium & Ranking View ("Рейтинг")
@app.get("/rating", response_class=HTMLResponse)
@app.get("/group/{group_id}/rating", response_class=HTMLResponse)
async def rating_podium(request: Request, group_id: Optional[str] = None):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    all_groups = db.get_all_boards()
    if not all_groups:
        raise HTTPException(status_code=404, detail="No groups found")
        
    selected_id = group_id or "eng-a1"
    current_group = db.get_board(selected_id) or db.get_board(all_groups[0]["id"])
    return templates.TemplateResponse(request=request, name="rating.html", context={
        "current_group": current_group,
        "all_groups": all_groups,
        "current_user": user
    })

# Screen 5: Settings ("Настройки баллов")
@app.get("/settings", response_class=HTMLResponse)
@app.get("/group/{group_id}/settings", response_class=HTMLResponse)
async def settings_view(request: Request, group_id: Optional[str] = None):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    all_groups = db.get_all_boards()
    group = db.get_board(group_id or "eng-a1") or (db.get_board(all_groups[0]["id"]) if all_groups else None)
    return templates.TemplateResponse(request=request, name="settings.html", context={"group": group, "current_user": user})

# Screen 6: Classroom / TV Fullscreen View ("Полный просмотр")
@app.get("/group/{group_id}/tv", response_class=HTMLResponse)
@app.get("/board/{group_id}/tv", response_class=HTMLResponse)
async def classroom_tv_view(request: Request, group_id: str):
    group = db.get_board(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    user = get_current_user(request)
    return templates.TemplateResponse(request=request, name="classroom_tv.html", context={"group": group, "current_user": user})

# Public View for Parents & Students (NO REGISTRATION REQUIRED)
@app.get("/public/group/{group_id}", response_class=HTMLResponse)
@app.get("/view/{group_id}", response_class=HTMLResponse)
@app.get("/parent/{group_id}", response_class=HTMLResponse)
async def public_parent_view(request: Request, group_id: str):
    group = db.get_board(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    return templates.TemplateResponse(request=request, name="public_parent.html", context={"group": group})

# History & Analytics pages
@app.get("/history", response_class=HTMLResponse)
async def history_view(request: Request):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM activity_log ORDER BY timestamp DESC LIMIT 50")
    logs = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return templates.TemplateResponse(request=request, name="history.html", context={"logs": logs, "current_user": user})

@app.get("/analytics", response_class=HTMLResponse)
async def analytics_view(request: Request):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    return templates.TemplateResponse(request=request, name="analytics.html", context={"current_user": user})

# Keep /choose for classic board creator
@app.get("/choose", response_class=HTMLResponse)
async def choose_board_type(request: Request):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    return templates.TemplateResponse(request=request, name="choose.html", context={"current_user": user})

@app.get("/new", response_class=HTMLResponse)
async def new_board(request: Request, type: str = "leaderboard"):
    user = require_auth(request)
    if not user:
        return RedirectResponse(url="/login?error=Сначала войдите в систему", status_code=303)
    return templates.TemplateResponse(request=request, name="new_board.html", context={"board_type": type, "current_user": user})

# Mobile Scorekeeper link
@app.get("/group/{group_id}/scorekeeper", response_class=HTMLResponse)
@app.get("/board/{group_id}/scorekeeper", response_class=HTMLResponse)
async def scorekeeper_view(request: Request, group_id: str, token: Optional[str] = None):
    group = db.get_board(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return templates.TemplateResponse(request=request, name="scorekeeper.html", context={"board": group, "token": token or group["scorekeeper_token"]})

# --- REST API Endpoints ---

@app.post("/api/groups")
async def create_group_endpoint(
    title: str = Form(...),
    description: str = Form(""),
    card_theme: str = Form("blue"),
    participants_raw: Optional[str] = Form(None)
):
    existing = db.find_recent_board_by_title(title, within_seconds=15)
    if existing:
        return RedirectResponse(url=f"/group/{existing['id']}", status_code=303)

    icons_map = {
        "blue": "big_ben",
        "pink": "bus",
        "mint": "headphones",
        "amber": "palm",
        "purple": "book"
    }
    icon = icons_map.get(card_theme, "trophy")
    
    board = db.create_board(
        title=title.strip(),
        board_type="leaderboard",
        description=description,
        card_theme=card_theme,
        icon=icon,
        metric_name="Звезды",
        metric_unit="⭐"
    )
    
    if participants_raw:
        lines = [line.strip() for line in participants_raw.split("\n") if line.strip()]
        emojis = ["👧", "🐼", "🦊", "🦁", "🐱", "🚀", "🌸", "⚡", "🌟", "🎯", "🦄", "🐻"]
        for idx, line in enumerate(lines):
            avatar = emojis[idx % len(emojis)]
            db.add_participant(board["id"], name=line, avatar=avatar, initial_score=0)

    return RedirectResponse(url=f"/group/{board['id']}", status_code=303)

@app.post("/api/boards")
async def create_board_endpoint(
    title: str = Form(...),
    board_type: str = Form("leaderboard"),
    description: str = Form(""),
    metric_name: str = Form("Звезды"),
    metric_unit: str = Form("⭐"),
    sort_direction: str = Form("desc"),
    target_goal: float = Form(0.0),
    theme: str = Form("purple"),
    columns_raw: Optional[str] = Form(None),
    participants_raw: Optional[str] = Form(None)
):
    existing = db.find_recent_board_by_title(title, within_seconds=15)
    if existing:
        return RedirectResponse(url=f"/group/{existing['id']}", status_code=303)

    cols = []
    if columns_raw:
        cols = [c.strip() for c in columns_raw.split(",") if c.strip()]
        
    board = db.create_board(
        title=title.strip(),
        board_type=board_type,
        description=description,
        metric_name=metric_name,
        metric_unit=metric_unit,
        sort_direction=sort_direction,
        target_goal=target_goal,
        theme=theme,
        columns_config=cols
    )
    
    if participants_raw:
        lines = [line.strip() for line in participants_raw.split("\n") if line.strip()]
        emojis = ["👧", "🐼", "🦊", "🦁", "🐱", "🚀", "🌸", "⚡", "🌟", "🎯", "🦄", "🐻"]
        for idx, line in enumerate(lines):
            avatar = emojis[idx % len(emojis)]
            db.add_participant(board["id"], name=line, avatar=avatar, initial_score=0)

    return RedirectResponse(url=f"/group/{board['id']}", status_code=303)

class ScoreUpdatePayload(BaseModel):
    delta: Optional[float] = None
    exact_score: Optional[float] = None
    column_key: Optional[str] = None

@app.post("/api/boards/{board_id}/participants/{participant_id}/score")
async def update_score_endpoint(board_id: str, participant_id: str, payload: ScoreUpdatePayload):
    board_before = db.get_board(board_id)
    if not board_before:
        raise HTTPException(status_code=404, detail="Group not found")
        
    prev_leader_id = board_before["participants"][0]["id"] if board_before["participants"] else None

    result = db.update_score(
        board_id=board_id,
        participant_id=participant_id,
        delta=payload.delta,
        exact_score=payload.exact_score,
        column_key=payload.column_key
    )
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
        
    board_after = db.get_board(board_id)
    new_leader_id = board_after["participants"][0]["id"] if board_after["participants"] else None
    is_new_first = (new_leader_id == participant_id and prev_leader_id != participant_id)

    diff_text = f"{'+' if result['score'] > result['old_score'] else ''}{result['score'] - result['old_score']:.1f}".rstrip('0').rstrip('.')
    log_msg = f"{result['name']} баллы обновлены: {result['score']:g} ({diff_text})"

    # Broadcast to all live viewers, TV screens, and scorekeepers!
    await manager.broadcast_to_board(board_id, {
        "type": "score_update",
        "data": result,
        "is_new_first": is_new_first,
        "message": log_msg
    })
    
    return result

class ParticipantCreatePayload(BaseModel):
    name: str
    team: Optional[str] = ""
    avatar: Optional[str] = "👤"
    score: Optional[float] = 0

@app.post("/api/boards/{board_id}/participants")
async def add_participant_endpoint(board_id: str, payload: ParticipantCreatePayload):
    p = db.add_participant(
        board_id=board_id,
        name=payload.name,
        team=payload.team or "",
        avatar=payload.avatar or "👤",
        initial_score=payload.score or 0
    )
    await manager.broadcast_to_board(board_id, {"type": "reload"})
    return p

class ProfileUpdatePayload(BaseModel):
    name: str
    avatar: str = "👤"
    score: float = 0
    team: Optional[str] = ""
    avatar_bg: Optional[str] = "sky"
    row_bg: Optional[str] = "default"

@app.post("/api/boards/{board_id}/participants/{participant_id}/profile")
async def update_participant_profile_endpoint(board_id: str, participant_id: str, payload: ProfileUpdatePayload):
    updated = db.update_participant_profile(
        board_id=board_id,
        participant_id=participant_id,
        name=payload.name,
        avatar=payload.avatar,
        score=payload.score,
        team=payload.team or "",
        avatar_bg=payload.avatar_bg or "sky",
        row_bg=payload.row_bg or "default"
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Student not found")
        
    await manager.broadcast_to_board(board_id, {
        "type": "profile_update",
        "data": updated,
        "message": f"Профиль ученика {payload.name} обновлен"
    })
    return updated

class BackgroundUpdatePayload(BaseModel):
    bg_theme: str

@app.post("/api/boards/{board_id}/background")
async def update_background_endpoint(board_id: str, payload: BackgroundUpdatePayload):
    success = db.update_group_background(board_id, payload.bg_theme)
    if not success:
        raise HTTPException(status_code=404, detail="Group not found")
        
    await manager.broadcast_to_board(board_id, {
        "type": "background_update",
        "bg_theme": payload.bg_theme
    })
    return {"success": True, "bg_theme": payload.bg_theme}

@app.delete("/api/boards/{board_id}/participants/{participant_id}")
async def delete_participant_endpoint(board_id: str, participant_id: str):
    success = db.delete_participant(board_id, participant_id)
    if not success:
        raise HTTPException(status_code=404, detail="Student not found")
    await manager.broadcast_to_board(board_id, {"type": "reload"})
    return {"success": True}

class GroupEditPayload(BaseModel):
    title: str
    description: Optional[str] = ""
    card_theme: Optional[str] = "blue"
    icon: Optional[str] = "trophy"
    metric_name: Optional[str] = "Звезды"
    metric_unit: Optional[str] = "⭐"

class GroupDuplicatePayload(BaseModel):
    title: Optional[str] = None
    include_participants: Optional[bool] = True
    reset_scores: Optional[bool] = True

@app.get("/api/groups/{group_id}")
async def get_group_api(group_id: str):
    group = db.get_board(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    return group

@app.post("/api/groups/{group_id}/edit")
async def edit_group_endpoint(group_id: str, payload: GroupEditPayload):
    success = db.update_group_info(
        board_id=group_id,
        title=payload.title,
        description=payload.description or "",
        card_theme=payload.card_theme or "blue",
        icon=payload.icon or "trophy",
        metric_name=payload.metric_name or "Звезды",
        metric_unit=payload.metric_unit or "⭐"
    )
    if not success:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    updated = db.get_board(group_id)
    await manager.broadcast_to_board(group_id, {"type": "reload"})
    return {"success": True, "group": updated}

@app.post("/api/groups/{group_id}/duplicate")
async def duplicate_group_endpoint(group_id: str, payload: GroupDuplicatePayload):
    new_group = db.duplicate_board(
        source_board_id=group_id,
        new_title=payload.title,
        include_participants=payload.include_participants if payload.include_participants is not None else True,
        reset_scores=payload.reset_scores if payload.reset_scores is not None else True
    )
    if not new_group:
        raise HTTPException(status_code=404, detail="Исходная группа не найдена")
    return {"success": True, "new_group": new_group}

@app.delete("/api/groups/{group_id}")
@app.post("/api/groups/{group_id}/delete")
async def delete_group_endpoint(group_id: str):
    success = db.delete_board(group_id)
    if not success:
        raise HTTPException(status_code=404, detail="Группа не найдена")
    return {"success": True}


# --- Publishing & Cloud Tunnel Helpers ---

def get_publish_info(request: Optional[Request] = None):
    public_url = (
        os.environ.get("RENDER_EXTERNAL_URL", "").strip()
        or os.environ.get("PUBLIC_URL", "").strip()
    )

    if not public_url:
        tunnel_file = os.path.join(BASE_DIR, "tunnel_url.txt")
        if os.path.exists(tunnel_file):
            try:
                with open(tunnel_file, "r", encoding="utf-8") as f:
                    public_url = f.read().strip()
            except Exception:
                pass

    if not public_url and request is not None:
        base_url = str(request.base_url).rstrip("/")
        if _is_https(request) and base_url.startswith("http://"):
            base_url = "https://" + base_url[len("http://"):]
        public_url = base_url

    port = int(os.environ.get("PORT", 8080))
    is_cloud = bool(os.environ.get("RENDER") or os.environ.get("RENDER_EXTERNAL_URL"))

    # Find local LAN IP only in local environments
    local_ip = "127.0.0.1"
    if not is_cloud:
        try:
            import socket
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            pass

    local_url = public_url if is_cloud and public_url else f"http://{local_ip}:{port}"

    return {
        "is_published": bool(public_url and public_url.startswith("http")),
        "public_url": public_url,
        "local_ip": local_ip,
        "local_url": local_url,
        "port": port,
        "is_cloud": is_cloud
    }

templates.env.globals["get_publish_info"] = get_publish_info

@app.get("/api/publish/info")
async def publish_info_endpoint(request: Request):
    return get_publish_info(request)

class SetPublishUrlPayload(BaseModel):
    public_url: str

@app.post("/api/publish/set-url")
async def set_publish_url(payload: SetPublishUrlPayload):
    url = payload.public_url.strip()
    tunnel_file = os.path.join(BASE_DIR, "tunnel_url.txt")
    with open(tunnel_file, "w", encoding="utf-8") as f:
        f.write(url)
    return {"success": True, "public_url": url}

# --- Real-Time WebSocket Endpoint ---

@app.websocket("/ws/board/{board_id}")
async def websocket_board(websocket: WebSocket, board_id: str):
    await manager.connect(board_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(board_id, websocket)


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)

