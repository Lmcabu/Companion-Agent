from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.deps import get_supabase_service
from app.models.schemas import HealthResponse
from app.routes import chat, checkin, memory, messages, mood, planwise, reflection
from app.services.proactive_service import start_scheduler, stop_scheduler
from app.services.supabase_service import SupabasePersistence


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler(tz=get_settings().scheduler_tz)
    yield
    stop_scheduler()


app = FastAPI(title="Companion Agent API", version="0.1.0-mvp", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(messages.router)
app.include_router(mood.router)
app.include_router(memory.router)
app.include_router(checkin.router)
app.include_router(reflection.router)
app.include_router(planwise.router)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    store = get_supabase_service()
    is_supabase = isinstance(store, SupabasePersistence)
    return HealthResponse(
        status="ok",
        store="supabase" if is_supabase else "memory",
        store_type=type(store).__name__,
    )
