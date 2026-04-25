from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.database import engine, Base
from app.routers import auth, users, archives, vaccines, points, appointments, admin
from app.routers import questionnaire, observation, second_dose, import_data
from app.config import settings

logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.SCHEDULER_ENABLED:
        try:
            from app.services.scheduler import start_scheduler, stop_scheduler
            start_scheduler()
            logger.info("调度器已启动")
        except Exception as e:
            logger.error(f"调度器启动失败: {str(e)}")
        
        yield
        
        try:
            from app.services.scheduler import stop_scheduler
            stop_scheduler()
            logger.info("调度器已停止")
        except Exception as e:
            logger.error(f"调度器停止失败: {str(e)}")
    else:
        logger.info("调度器已在配置中禁用")
        yield

app = FastAPI(
    title="社区疫苗预约系统",
    description="社区疫苗预约管理系统API",
    version="1.2.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])
app.include_router(archives.router, prefix="/api/archives", tags=["接种档案"])
app.include_router(vaccines.router, prefix="/api/vaccines", tags=["疫苗管理"])
app.include_router(points.router, prefix="/api/points", tags=["接种点管理"])
app.include_router(appointments.router, prefix="/api/appointments", tags=["预约管理"])
app.include_router(admin.router, prefix="/api/admin", tags=["后台管理"])
app.include_router(questionnaire.router, prefix="/api/questionnaires", tags=["问卷管理"])
app.include_router(observation.router, prefix="/api/observations", tags=["留观管理"])
app.include_router(second_dose.router, prefix="/api/second-doses", tags=["第二针管理"])
app.include_router(import_data.router, prefix="/api/import", tags=["数据导入"])

@app.get("/")
def root():
    return {
        "message": "社区疫苗预约系统API",
        "version": "1.2.0",
        "scheduler_enabled": settings.SCHEDULER_ENABLED,
        "notification_provider": settings.NOTIFICATION_PROVIDER.value
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
