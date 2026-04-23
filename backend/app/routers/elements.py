"""
申报要素 API 路由
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.elements_service import ElementsService

router = APIRouter(prefix="/api/elements", tags=["申报要素"])


@router.get("/statistics/overview")
async def get_statistics(db: Session = Depends(get_db)):
    """获取数据统计概览"""
    return ElementsService.get_statistics(db)


@router.get("/{hs_code}/summary")
async def get_elements_summary(
    hs_code: str,
    db: Session = Depends(get_db),
):
    """获取申报要素简要文本"""
    if not hs_code.isdigit() or len(hs_code) != 10:
        raise HTTPException(status_code=400, detail="HS编码必须为10位数字")
    summary = ElementsService.get_summary(db, hs_code)
    if not summary:
        raise HTTPException(status_code=404, detail="未找到该HS编码")
    return {"hs_code": hs_code, "elements_summary": summary}


@router.get("/{hs_code}")
async def get_elements(
    hs_code: str,
    db: Session = Depends(get_db),
):
    """获取指定 HS 编码的申报要素详情"""
    if not hs_code.isdigit() or len(hs_code) != 10:
        raise HTTPException(status_code=400, detail="HS编码必须为10位数字")

    detail = ElementsService.get_detail(db, hs_code)
    if not detail:
        raise HTTPException(status_code=404, detail="未找到该HS编码")

    return detail


@router.get("")
async def list_goods(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页条数"),
    keyword: str = Query("", max_length=200, description="关键词搜索"),
    hs_code_prefix: str = Query("", max_length=10, pattern=r"^\d*$", description="HS编码前缀"),
    db: Session = Depends(get_db),
):
    """分页查询商品列表"""
    result = ElementsService.list_goods(
        db=db,
        page=page,
        page_size=page_size,
        keyword=keyword,
        hs_code_prefix=hs_code_prefix,
    )
    return result


@router.get("/statistics/overview")
async def get_statistics(db: Session = Depends(get_db)):
    """获取数据统计概览"""
    return ElementsService.get_statistics(db)
