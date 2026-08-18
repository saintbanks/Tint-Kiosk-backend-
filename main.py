from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from models import (
    Base, Customer, Vehicle, WorkOrder, Appointment,
    VehicleClass, ServiceType, FilmGrade, WorkOrderStatus, BookingType
)
from sms_service import sms_service

DATABASE_URL = "sqlite:///./kiosk_shop.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Kiosk Backend API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic Validation Schemas
class EstimateRequest(BaseModel):
    vehicle_class: VehicleClass
    service_type: ServiceType
    film_grade: FilmGrade
    coverage_package: str
    old_tint_removal: bool = False
    sunstrip: bool = False
    windshield: bool = False

class EstimateResponse(BaseModel):
    subtotal: float
    tax_amount: float
    total_price: float
    estimated_duration_minutes: int

class WorkOrderCreate(BaseModel):
    full_name: str
    phone_number: str
    email: EmailStr
    year: int
    make: str
    model: str
    trim: Optional[str] = None
    vehicle_class: VehicleClass
    service_type: ServiceType
    film_grade: FilmGrade
    current_vlt: Optional[int] = None
    target_vlt: Optional[str] = None
    coverage_package: str
    old_tint_removal: bool = False
    sunstrip: bool = False
    windshield: bool = False
    booking_type: BookingType
    appointment_time: Optional[datetime] = None
    signature_blob: str

@app.get("/")
def read_root():
    return {"status": "online", "message": "Apex Tint Kiosk API is running"}

@app.post("/api/estimate", response_model=EstimateResponse)
def calculate_estimate(req: EstimateRequest):
    subtotal = 0.0
    duration = 60

    if req.service_type in [ServiceType.AUTOMOTIVE_TINT]:
        if req.film_grade == FilmGrade.CARBON:
            subtotal += 250.0
        elif req.film_grade == FilmGrade.CERAMIC:
            subtotal += 400.0

        if req.coverage_package == "Front Doors Only":
            subtotal *= 0.5
            duration = 45
        elif req.coverage_package == "Full Vehicle":
            duration = 120

        multipliers = {
            VehicleClass.COUPE: 1.0,
            VehicleClass.SEDAN: 1.0,
            VehicleClass.TRUCK: 1.0,
            VehicleClass.MID_SUV: 1.15,
            VehicleClass.LARGE_SUV_VAN: 1.25,
        }
        subtotal *= multipliers.get(req.vehicle_class, 1.0)

        if req.old_tint_removal:
            subtotal += 100.0
            duration += 60
        if req.sunstrip:
            subtotal += 50.0
            duration += 20
        if req.windshield:
            subtotal += 150.0
            duration += 45

    elif req.service_type in [ServiceType.VINYL_WRAP, ServiceType.CHROME_DELETE]:
        subtotal = 350.0
        duration = 180

    tax_amount = round(subtotal * 0.08, 2)
    total_price = round(subtotal + tax_amount, 2)

    return EstimateResponse(
        subtotal=round(subtotal, 2),
        tax_amount=tax_amount,
        total_price=total_price,
        estimated_duration_minutes=duration
    )

@app.get("/api/available-slots")
def get_available_slots(date_str: str, duration: int = 120, db: Session = Depends(get_db)):
    slots = []
    base_date = datetime.strptime(date_str, "%Y-%m-%d")
    opening_time = base_date.replace(hour=8, minute=0, second=0)
    
    for i in range(5):
        slot_time = opening_time + timedelta(hours=i*2)
        slots.append({
            "slot_iso": slot_time.isoformat(),
            "display_time": slot_time.strftime("%I:%00 %p"),
            "available": True
        })
    return slots

@app.post("/api/work-orders")
def create_work_order(data: WorkOrderCreate, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.phone_number == data.phone_number).first()
    if not customer:
        customer = Customer(full_name=data.full_name, phone_number=data.phone_number, email=data.email)
        db.add(customer)
        db.commit()
        db.refresh(customer)

    vehicle = Vehicle(
        customer_id=customer.id, year=data.year, make=data.make,
        model=data.model, trim=data.trim, vehicle_class=data.vehicle_class
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)

    est = calculate_estimate(EstimateRequest(
        vehicle_class=data.vehicle_class, service_type=data.service_type,
        film_grade=data.film_grade, coverage_package=data.coverage_package,
        old_tint_removal=data.old_tint_removal, sunstrip=data.sunstrip, windshield=data.windshield
    ))

    work_order = WorkOrder(
        customer_id=customer.id, vehicle_id=vehicle.id, service_type=data.service_type,
        film_grade=data.film_grade, current_vlt=data.current_vlt, target_vlt=data.target_vlt,
        coverage_package=data.coverage_package, old_tint_removal=data.old_tint_removal,
        sunstrip=data.sunstrip, windshield=data.windshield, subtotal=est.subtotal,
        tax_amount=est.tax_amount, total_price=est.total_price,
        status=WorkOrderStatus.IN_QUEUE, signature_blob=data.signature_blob
    )
    db.add(work_order)
    db.commit()
    db.refresh(work_order)

    app_time = data.appointment_time if data.booking_type == BookingType.FUTURE_APPOINTMENT else datetime.utcnow()
    appointment = Appointment(
        work_order_id=work_order.id, booking_type=data.booking_type,
        start_time=app_time, estimated_duration_minutes=est.estimated_duration_minutes,
        assigned_bay="Bay 1"
    )
    db.add(appointment)
    db.commit()

    sms_service.send_intake_confirmation(
        phone=customer.phone_number,
        customer_name=customer.full_name,
        order_id=work_order.id,
        total=work_order.total_price
    )

    return {"status": "success", "work_order_id": work_order.id, "total": work_order.total_price}
