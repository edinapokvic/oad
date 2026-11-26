from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["example"])

@router.get("/magic-number/")
def get_magic_number():
    return 42