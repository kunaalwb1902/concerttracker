from fastapi import APIRouter

from app.api.routes import agent, artists, auth, events, prices, pulse, sync


api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(artists.router, prefix="/artists", tags=["artists"])
api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(prices.router, prefix="/prices", tags=["prices"])
api_router.include_router(sync.router, prefix="/sync", tags=["sync"])
api_router.include_router(agent.router, prefix="/agent", tags=["agent"])
api_router.include_router(pulse.router, prefix="/pulse", tags=["pulse"])
