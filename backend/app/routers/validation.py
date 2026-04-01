"""
校验 API 路由
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ValidationRequest, ValidationResponse
from app.services.validation_service import ValidationService

router = APIRouter(prefix="/api/validation", tags=["要素校验"])


@router.post("/check", response_model=ValidationResponse)
async def check_elements(
    request: ValidationRequest,
    db: Session = Depends(get_db),
):
    """校验申报要素完整性：LangGraph 四节点工作流"""
    result = await ValidationService.validate(
        db=db,
        hs_code=request.hs_code,
        filled_elements=request.filled_elements,
    )
    return result
