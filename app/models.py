from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    ForeignKey,
    Table,
    DateTime,
    Boolean,
    Enum as SqlEnum,
    Text
)
from sqlalchemy.orm import relationship, DeclarativeBase
from datetime import datetime
import enum

class BaseModel(DeclarativeBase):
    pass

class UserRole(enum.Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"

student_course_association = Table(
    'student_course_association',
    BaseModel.metadata,
    Column('student_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('course_id', Integer, ForeignKey('courses.id'), primary_key=True)
)

class UserModel(BaseModel):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    is_superuser = Column(Boolean, default=False)
    role = Column(SqlEnum(UserRole), nullable=False, default=UserRole.student)
    created_at = Column(DateTime, default=datetime.utcnow)

    profile = relationship("ProfileModel", back_populates="user", uselist=False, cascade="all, delete-orphan")
    courses = relationship("CourseModel", secondary=student_course_association, back_populates="students")
    attendance_records = relationship("AttendanceModel", back_populates="student", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(username='{self.username}', role='{self.role.value}')>"

class ProfileModel(BaseModel):
    __tablename__ = "profiles"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    bio = Column(Text, nullable=True)
    phone_number = Column(String(20), nullable=True)
    
    user = relationship("UserModel", back_populates="profile")

    def __repr__(self):
        return f"<Profile for User ID: {self.user_id}>"

class CourseModel(BaseModel):
    __tablename__ = "courses"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    
    students = relationship("UserModel", secondary=student_course_association, back_populates="courses")
    timetable = relationship("AttendanceModel", back_populates="course", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Course(name='{self.name}')>"

class AttendanceModel(BaseModel):
    __tablename__ = "attendance"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    
    attendance_date = Column(Date, nullable=False)
    is_present = Column(Boolean, default=False, nullable=False)
    comment = Column(String(255), nullable=True)
    
    student = relationship("UserModel", back_populates="attendance_records")
    course = relationship("CourseModel", back_populates="timetable")
    


    def __repr__(self):
        return f"<Attendance(student_id={self.student_id}, date={self.date}, present={self.is_present})>"

class Blacklist(BaseModel):
    __tablename__ = "blacklist"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    token = Column(String(500), nullable=False, index=True)
    blacklisted_on = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return self.token