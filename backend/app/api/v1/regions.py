from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.case import RegionMappingCreate, RegionMappingResponse
from app.services.case_service import (
    create_region_mapping, list_region_mappings, init_region_mappings,
)
from app.core.region import ALL_REGIONS, REGION_GROUPS, extract_region, resolve_region_group

router = APIRouter(prefix="/regions", tags=["regions"])


@router.get("", response_model=list[RegionMappingResponse])
async def list_regions_api(db: AsyncSession = Depends(get_db)):
    return await list_region_mappings(db)


@router.post("/init", response_model=dict)
async def init_regions_api(db: AsyncSession = Depends(get_db)):
    count = await init_region_mappings(db)
    return {"initialized": count, "message": f"初始化了 {count} 个区域映射"}


@router.post("", response_model=RegionMappingResponse, status_code=201)
async def create_region_api(data: RegionMappingCreate, db: AsyncSession = Depends(get_db)):
    return await create_region_mapping(db, data)


@router.get("/extract")
async def extract_region_api(unit_name: str):
    region = extract_region(unit_name)
    if not region:
        raise HTTPException(status_code=404, detail=f"无法从 '{unit_name}' 提取区域信息")
    return {"unit_name": unit_name, "region": region}


@router.get("/groups")
async def list_region_groups_api():
    return REGION_GROUPS


@router.get("/all")
async def list_all_regions_api():
    return {"regions": ALL_REGIONS, "total": len(ALL_REGIONS)}
