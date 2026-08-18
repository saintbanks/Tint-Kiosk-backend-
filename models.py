import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class VehicleClass(str, enum.Enum):
    COUPE = "Coupe"
    SEDAN = "Sedan"
    TRUCK = "Truck"
    MID_SUV = "Mid-Size SUV / Crossover"
    LARGE_SUV_VAN = "Large SUV / Minivan"

class ServiceType(str, enum.Enum):
    AUTOMOTIVE_TINT = "Automotive Tint"
    VINYL_WRAP = "Vinyl Wrap"
    CHROME_DELETE = "Chrome Delete"
    CERAMIC_COATING = "Ceramic Coating"

class FilmGrade(str, enum.Enum):
    CARBON = "Carbon Film"
    CERAMIC = "Ceramic Film"

class WorkOrderStatus(str, enum.Enum):
    DRAFT = "Draft"
    IN_QUEUE = "In Queue"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

class BookingType(str, enum.Enum):
    WALK_IN = "Walk-In"
    FUTURE_APPOINTMENT = "Future Appointment"

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    phone_number = Column(String(20), nullable=False, index=True)
    email = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    vehicles = relationship("Vehicle", back_populates="customer")
    work_orders = relationship("WorkOrder", back_populates="customer")

class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    year = Column(Integer, nullable=False)
    make = Column(String(50), nullable=False)
    model = Column(String(50), nullable=False)
    trim = Column(String(50), nullable=True)
    vehicle_class = Column(Enum(VehicleClass), nullable=False)

    customer = relationship("Customer", back_populates="vehicles")
    work_orders = relationship("WorkOrder", back_populates="vehicle")

class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    
    service_type = Column(Enum(ServiceType), nullable=False)
    film_grade = Column(Enum(FilmGrade), nullable=False)
    current_vlt = Column(Integer, nullable=True)
    target_vlt = Column(String(20), nullable=True)
    coverage_package = Column(String(100), nullable=False)
    old_tint_removal = Column(Boolean, default=False)
    sunstrip = Column(Boolean, default=False)
    windshield = Column(Boolean, default=False)
    
    subtotal = Column(Float, nullable=False)
    tax_amount = Column(Float, nullable=False)
    total_price = Column(Float, nullable=False)
    
    status = Column(Enum(WorkOrderStatus), default=WorkOrderStatus.IN_QUEUE)
    signature_blob = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="work_orders")
    vehicle = relationship("Vehicle", back_populates="work_orders")
    appointment = relationship("Appointment", back_populates="work_order", uselist=False)

class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, ForeignKey("work_orders.id"), nullable=False)
    booking_type = Column(Enum(BookingType), nullable=False)
    start_time = Column(DateTime, nullable=False)
    estimated_duration_minutes = Column(Integer, default=120)
    assigned_bay = Column(String(50), default="Bay 1")

    work_order = relationship("WorkOrder", back_populates="appointment")
