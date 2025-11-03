from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import date
import enum
class UserRole(str, enum.Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"

class UserSchema(BaseModel):
    username: str = Field(...)
    email: EmailStr = Field(...)
    password: str = Field(...)
    role: UserRole = Field(default=UserRole.student)

    class Config:
        json_schema_extra = {
            "example": {
                "username": "Yosin",
                "email": "Yosin@gmail.com",
                "password": "strongpassword123",
                "role": "student"
            }
        }

class UserLoginSchema(BaseModel):
    username: str = Field(...)
    password: str = Field(...)

    class Config:
        json_schema_extra = {
            "example": {
                "username": "Yosin",
                "password": "strongpassword123"
            }
        }

class ProfileSchema(BaseModel):
    bio: Optional[str] = Field(None)
    phone_number: Optional[str] = Field(None)

    class Config:
        json_schema_extra = {
            "example": {
                "bio": "Loves coding and learning new things.",
                "phone_number": "+1234567890"
            }
        }


class CourseCreateSchema(BaseModel):
    name: str = Field(...)
    description: Optional[str] = Field(None)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Introduction to Python",
                "description": "A beginner-friendly course on Python programming."
            }
        }


class AttendanceCreateSchema(BaseModel):
    student_id: int = Field(...)
    course_id: int = Field(...)
    attendance_date: date = Field(...)
    is_present: bool = Field(...)
    comment: Optional[str] = Field(None)

    class Config:
        json_schema_extra = {
            "example": {
                "student_id": 1,
                "course_id": 1,
                "attendance_date": "2025-11-03",
                "is_present": True,
                "comment": "Participated well in class."
            }
        }


class UserResponseSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole

class CourseResponseSchema(BaseModel):
    id: int
    name: str
    description: Optional[str]

class AttendanceResponseSchema(BaseModel):
    id: int
    attendance_date: date
    is_present: bool
    comment: Optional[str]

class UserDetailResponseSchema(UserResponseSchema):
    profile: Optional[ProfileSchema]
    courses: List[CourseResponseSchema] = []

class CourseDetailResponseSchema(CourseResponseSchema):
    students: List[UserResponseSchema] = []

class AttendanceDetailResponseSchema(AttendanceResponseSchema):
    student: UserResponseSchema
    course: CourseResponseSchema