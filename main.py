import os
from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from supabase import create_client, Client

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = FastAPI(title="Relu Consultancy Data Explorer")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/stats")
def get_stats():
    disney_rows = (
        supabase.table("disney_cruises")
        .select('"Destination / Region", "Departure Port", "Total Dates Count", "Is Holiday Cruise"')
        .execute()
        .data
        or []
    )
    ing_count = (
        supabase.table("ingredients_companies")
        .select('"Company Name"', count="exact")
        .limit(1)
        .execute()
        .count
        or 0
    )

    total_cruises = len(disney_rows)
    pacific_cruises = sum(
        1 for r in disney_rows if "pacific" in str(r.get("Destination / Region", "")).lower()
    )
    holiday_cruises = sum(
        1 for r in disney_rows if str(r.get("Is Holiday Cruise", "")).strip().lower() in ("yes", "true", "1")
    )
    multi_date_cruises = sum(
        1 for r in disney_rows if str(r.get("Total Dates Count", "0")).isdigit() and int(r["Total Dates Count"]) > 2
    )
    miami_london_cruises = sum(
        1
        for r in disney_rows
        if any(
            k in str(r.get("Departure Port", "")).lower()
            for k in ("miami", "london", "southampton")
        )
    )

    return {
        "total_cruises": total_cruises,
        "pacific_cruises": pacific_cruises,
        "holiday_cruises": holiday_cruises,
        "multi_date_cruises": multi_date_cruises,
        "miami_london_cruises": miami_london_cruises,
        "total_companies": ing_count,
    }


@app.get("/api/disney")
def get_disney(
    search: str = Query(default=""),
    holiday_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
):
    start = (page - 1) * limit
    end = start + limit - 1

    q = supabase.table("disney_cruises").select("*", count="exact")
    if search.strip():
        s = search.strip()
        q = q.or_(
            f'"Cruise Title".ilike.%{s}%,"Destination / Region".ilike.%{s}%,"Departure Port".ilike.%{s}%,"Ship Name".ilike.%{s}%'
        )
    if holiday_only:
        q = q.ilike('"Is Holiday Cruise"', "yes")

    res = q.range(start, end).execute()
    return {
        "page": page,
        "limit": limit,
        "total": res.count or 0,
        "items": res.data or [],
    }


@app.get("/api/ingredients")
def get_ingredients(
    search: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=25, ge=1, le=100),
):
    start = (page - 1) * limit
    end = start + limit - 1

    q = supabase.table("ingredients_companies").select("*", count="exact")
    if search.strip():
        s = search.strip()
        q = q.or_(
            f'"Company Name".ilike.%{s}%,"Categories".ilike.%{s}%,"Sales Markets".ilike.%{s}%,"Primary Business Activity".ilike.%{s}%'
        )

    res = q.range(start, end).execute()
    return {
        "page": page,
        "limit": limit,
        "total": res.count or 0,
        "items": res.data or [],
    }
