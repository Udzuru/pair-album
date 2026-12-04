from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import settings

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory="templates")


def _ctx(request: Request, **extra) -> dict:
    base = {
        "app_name": settings.app_name,
        "base_url": settings.base_url,
        "legal_entity": settings.legal_entity,
        "legal_inn": settings.legal_inn,
        "legal_email": settings.legal_email,
        "pro_price_rub": settings.pro_price_rub,
        "current_year": 2025,
    }
    base.update(extra)
    return base


def _render(request: Request, template: str, **extra) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name=template, context=_ctx(request, **extra))


@router.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return _render(request, "landing.html", page="landing")


@router.get("/app", response_class=HTMLResponse)
async def app_page(request: Request):
    return _render(request, "app.html", page="app")


@router.get("/pricing", response_class=HTMLResponse)
async def pricing(request: Request):
    return _render(request, "pricing.html", page="pricing")


@router.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return _render(request, "privacy.html", page="privacy")


@router.get("/terms", response_class=HTMLResponse)
async def terms(request: Request):
    return _render(request, "terms.html", page="terms")


@router.get("/cookies", response_class=HTMLResponse)
async def cookies(request: Request):
    return _render(request, "cookies.html", page="cookies")


@router.get("/billing/success", response_class=HTMLResponse)
async def billing_success(request: Request):
    return _render(request, "billing_success.html", page="billing")


@router.get("/billing/fail", response_class=HTMLResponse)
async def billing_fail(request: Request):
    return _render(request, "billing_fail.html", page="billing")
