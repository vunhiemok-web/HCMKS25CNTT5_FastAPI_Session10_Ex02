# Client gửi POST /memberships { card_number, customer_id }
#         │
#         ▼
# [Bước 1] SELECT kiểm tra customer_id có tồn tại trong bảng customers không
#         │
#         ├─ Không tồn tại (.first() trả về None)
#         │       └─→ raise HTTPException(404, "Khách hàng không tồn tại trên hệ thống")
#         │           → Response trả về theo cấu trúc 6 trường chuẩn (status_code=404)
#         │
#         └─ Tồn tại → tiếp tục
#                 │
#                 ▼
#         [Bước 2] SELECT kiểm tra card_number đã tồn tại trong bảng memberships chưa
#                 │
#                 ├─ Đã tồn tại (.first() trả về bản ghi)
#                 │       └─→ raise HTTPException(400, "Mã số thẻ thành viên này đã được sử dụng")
#                 │           → Response trả về theo cấu trúc 6 trường chuẩn (status_code=400)
#                 │
#                 └─ Chưa tồn tại → an toàn để ghi dữ liệu
#                         │
#                         ▼
#                 db.add(new_membership)
#                 db.commit()
#                 db.refresh(new_membership)
#                         │
#                         ▼
#                 Trả về Response 6 trường chuẩn (status_code=201, data=membership vừa tạo)

from fastapi import FastAPI, Depends, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db, Base, engine
from models import CustomerModel, MembershipModel
from schemas import MembershipCreate

app = FastAPI()

Base.metadata.create_all(bind=engine)


def build_response(request: Request, status_text: str, status_code: int, message: str, data=None):
    return {
        "status": status_text,
        "status_code": status_code,
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat(),
        "path": str(request.url.path),
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    body = build_response(
        request=request,
        status_text="error",
        status_code=exc.status_code,
        message=exc.detail,
        data=None,
    )
    return JSONResponse(status_code=exc.status_code, content=body)


@app.post("/memberships", status_code=status.HTTP_201_CREATED)
def create_membership(
    payload: MembershipCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    customer = (
        db.query(CustomerModel)
        .filter(CustomerModel.id == payload.customer_id)
        .first()
    )
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Khách hàng không tồn tại trên hệ thống",
        )

    existing_card = (
        db.query(MembershipModel)
        .filter(MembershipModel.card_number == payload.card_number)
        .first()
    )
    if existing_card is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã số thẻ thành viên này đã được sử dụng",
        )

    try:
        new_membership = MembershipModel(
            card_number=payload.card_number,
            customer_id=payload.customer_id,
        )
        db.add(new_membership)
        db.commit()
        db.refresh(new_membership)
    except Exception as e:
        db.rollback()
        print(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Lỗi hệ thống khi tạo thẻ thành viên",
        )
    return build_response(
        request=request,
        status_text="success",
        status_code=status.HTTP_201_CREATED,
        message="Tạo thẻ thành viên thành công",
        data={
            "id": new_membership.id,
            "card_number": new_membership.card_number,
            "customer_id": new_membership.customer_id,
        },
    )