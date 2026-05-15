from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.case import (
    CaseCreate, CaseUpdate, CaseResponse, CaseListResponse,
    RegionMappingCreate, RegionMappingResponse,
)
from app.services.case_service import (
    create_case, get_case, list_cases, update_case_by_pk, delete_case_by_pk,
    create_region_mapping, list_region_mappings, init_region_mappings,
)

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("", response_model=CaseResponse, status_code=201)
async def create_case_api(data: CaseCreate, db: AsyncSession = Depends(get_db)):
    existing = await get_case(db, data.case_id)
    if existing:
        raise HTTPException(status_code=409, detail=f"案件 {data.case_id} 已存在")
    return await create_case(db, data)


@router.get("", response_model=CaseListResponse)
async def list_cases_api(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    region: str | None = Query(None),
    first_label: str | None = Query(None),
    age_group: str | None = Query(None),
    parse_status: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    cases, total = await list_cases(db, page, page_size, region, first_label, age_group, parse_status)
    return CaseListResponse(
        total=total,
        items=[CaseResponse.model_validate(c) for c in cases],
        page=page,
        page_size=page_size,
    )


@router.get("/{case_id}", response_model=CaseResponse)
async def get_case_api(case_id: str, db: AsyncSession = Depends(get_db)):
    case = await get_case(db, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


@router.patch("/{case_id}", response_model=CaseResponse)
async def update_case_api(case_id: str, data: CaseUpdate, db: AsyncSession = Depends(get_db)):
    case = await get_case(db, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="案件不存在")
    updated = await update_case_by_pk(db, case.id, data)
    return updated


@router.delete("/{case_id}", status_code=204)
async def delete_case_api(case_id: str, db: AsyncSession = Depends(get_db)):
    case = await get_case(db, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="案件不存在")
    await delete_case_by_pk(db, case.id)
