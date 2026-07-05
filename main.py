from fastapi import FastAPI, HTTPException , status , Query
from pydantic import BaseModel, Field
from typing import Optional


app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]


class Carrier(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str

class Shipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: str

@app.post("/carriers")
def add_carreiers(carrier : Carrier):
    if carrier.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(
            status_code= status.HTTP_400_BAD_REQUEST,
            detail= "status không hợp lệ"
        )
    for i in carriers:
        if i["code"] == carrier.code:
            raise HTTPException(
                status_code= status.HTTP_409_CONFLICT,
                detail= "Code đã tồn tại"
            )
    new_carrier = {
        "id": len(carriers) + 1,
        "code": carrier.code,
        "name": carrier.name,
        "max_weight_capacity": carrier.max_weight_capacity,
        "status": carrier.status
    }
    carriers.append(new_carrier)
    return {
        "message": "Thêm thành công",
        "data": new_carrier
    }

@app.get("/carriers")
def get_data():
    return carriers

@app.get("/carriers/{carrier_id}")
def get_carrier_byID(carrier_id: int):
    for i in carriers:
        if i["id"] == carrier_id:
            return i
    raise HTTPException(
        status_code=404,
        detail="Không tìm thấy id hợp lệ"
    )

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int  , carrier: Carrier):
    if carrier.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(
            status_code= status.HTTP_400_BAD_REQUEST,
            detail= "status không hợp lệ"
        )
    for i in carriers:
        if i["id"] == carrier_id:
            i.update(carrier.model_dump())
            return i
        
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Không tìm thấy id hợp lệ"
    )

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for i in carriers:
        if i["id"] == carrier_id:
            carriers.remove(i)
            return {
            "message": "Đã xóa thành công"
            }
        
    raise HTTPException(
        status_code=404,
        detail="Không tìm thấy id hợp lệ"
    )

@app.post("/shipments")
def add_shipment(shipment : Shipment):
    if shipment.shift not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(
            status_code= status.HTTP_400_BAD_REQUEST,
            detail= "shift không hợp lệ"
        )

    carrier = None

    for i in carriers:
        if i["id"] == shipment.carrier_id:
            carrier = i
            break

    if carrier is None:
        raise HTTPException(
            status_code=404,
            detail="Carrier not found"
        )

    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=400,
            detail="Carrier không hoạt động"
        )

    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=400,
            detail="Vượt quá tải trọng cho phép"
        )

    for i in shipments:
        if (
            i["carrier_id"] == shipment.carrier_id
            and i["dispatch_date"] == shipment.dispatch_date
            and i["shift"] == shipment.shift
        ):
            raise HTTPException(
                status_code=400,
                detail="Carrier đã có chuyến hàng trong ca này"
            )

    new_shipment = {
        "id": len(shipments) + 1,
        "carrier_id": shipment.carrier_id,
        "order_reference": shipment.order_reference,
        "total_weight": shipment.total_weight,
        "dispatch_date": shipment.dispatch_date,
        "shift": shipment.shift
    }

    shipments.append(new_shipment)

    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments

@app.get("/carriers")
def find_carrier(
    keyword: Optional[str] = Query(None, description="Tìm kiếm không phân biệt chữ hoa/thường theo code hoặc name"),
    status : Optional[str] = Query (None, description="Lọc chính xác theo trạng thái hoạt động của đối tác."),
    min_weight : Optional [str] = Query(None, description="Lọc ra các đối tác có năng lực vận chuyển tối đa (max_weight_capacity) từ mức cấu hình này trở lên.")
):
    lst = carriers

    if keyword:
        lst = [c for c in lst if keyword.lower() in c["name"].lower() or keyword.lower() in c["code"].lower()]

    if status:
        lst = [c for c in lst if c["status"] == status]

    if min_weight is not None:
        lst = [c for c in lst if c["max_weight_capacity"] >= min_weight]

    return lst