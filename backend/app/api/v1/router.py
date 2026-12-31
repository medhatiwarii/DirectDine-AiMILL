from fastapi import APIRouter

from app.api.v1 import ai, audit, auth, billing, dashboard, direct, finance, health, inventory, kitchen, menu, orders, roles, tables, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(audit.router)
api_router.include_router(dashboard.router)
api_router.include_router(menu.router)
api_router.include_router(tables.router)
api_router.include_router(orders.router)
api_router.include_router(kitchen.router)
api_router.include_router(billing.router)
api_router.include_router(inventory.router)
api_router.include_router(direct.router)
api_router.include_router(finance.router)
api_router.include_router(ai.router)
