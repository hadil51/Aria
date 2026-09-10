from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, documents, health
from app.config import settings
from app.graph.build import build_graph
from app.memory.checkpointer import close_pool, get_checkpointer
from app.observability import configure_langsmith
from app.safety.audit import close_audit_pool, ensure_audit_table


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_langsmith()
    ensure_audit_table()
    checkpointer = get_checkpointer()
    app.state.graph = build_graph(checkpointer=checkpointer)
    yield
    close_pool()
    close_audit_pool()


app = FastAPI(title="Aria", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(chat.router, prefix="/chat")
app.include_router(documents.router, prefix="/documents")
