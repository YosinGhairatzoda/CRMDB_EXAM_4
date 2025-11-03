from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from .schemas import *
from .models import *
from db_config import get_my_db
from .helpers import hash_password, verify_password
from .auth import sign_jwt, security, admin_required, teacher_required, get_current_user

api = APIRouter()

@api.post("/register", tags=['auth'])
async def register_views(user_data:UserSchema, db:Session = Depends(get_my_db)):
    oldemail = db.query(UserModel).filter(UserModel.email == user_data.email).first()
    if oldemail:
        raise HTTPException(status_code=400,detail="email already exist")
    pas_hash = hash_password(user_data.password)
    user = UserModel(username=user_data.username,email=user_data.email,password=pas_hash, role=user_data.role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@api.post("/login", tags=['auth'])
async def login_view(user_data: UserLoginSchema, db: Session = Depends(get_my_db)):
    user = db.query(UserModel).filter(UserModel.username == user_data.username).first()
    if not user or not verify_password(user_data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = sign_jwt(user.email)
    return token

@api.post("/logout", tags=['auth'])
async def logout_view(db: Session = Depends(get_my_db), credentials:HTTPAuthorizationCredentials=Depends(security)):
    jwt_token=credentials.credentials
    blacklisted_token = Blacklist(token=jwt_token)
    db.add(blacklisted_token)
    db.commit()
    return {"message": "Successfully logged out"}

@api.get("/users", tags=['users'], response_model=List[UserResponseSchema])
async def get_users(db: Session = Depends(get_my_db), current_user: UserModel = Depends(admin_required)):
    all_users = db.query(UserModel).all()
    return all_users
    
@api.get("/users/me", tags=['users'], response_model=UserDetailResponseSchema)
async def get_me(current_user: UserModel = Depends(get_current_user)):
    return current_user

@api.get("/users/me/attendance", tags=['users'], response_model=List[AttendanceDetailResponseSchema])
async def get_my_attendance(current_user: UserModel = Depends(get_current_user), db: Session = Depends(get_my_db)):
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=403, detail="This endpoint is for students only")
    my_records = db.query(AttendanceModel).filter(AttendanceModel.student_id == current_user.id).all()
    return my_records

@api.delete("/users/{user_id}", tags=['users'])
async def delete_user(user_id: int, db: Session = Depends(get_my_db), current_user: UserModel = Depends(admin_required)):
    user_to_delete = db.query(UserModel).filter(UserModel.id == user_id).first()
    if not user_to_delete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    db.delete(user_to_delete)
    db.commit()
    return {"message": "User deleted successfully"}

@api.put("/users/profile", tags=['users'])
async def update_user_profile(profile_data: ProfileSchema, db: Session = Depends(get_my_db), current_user: UserModel = Depends(get_current_user)):
    if not current_user.profile:
        new_profile = ProfileModel(**profile_data.model_dump(), user_id=current_user.id)
        db.add(new_profile)
    else:
        current_user.profile.bio = profile_data.bio
        current_user.profile.phone_number = profile_data.phone_number
    db.commit()
    return {"message": "Profile updated successfully"}

@api.post("/courses", tags=['courses'])
async def create_course(course_data: CourseCreateSchema, db: Session = Depends(get_my_db), current_user: UserModel = Depends(teacher_required)):
    new_course = CourseModel(**course_data.model_dump())
    db.add(new_course)
    db.commit()
    db.refresh(new_course)
    return {"message": "Course created successfully"}
    
@api.post("/courses/add-student", tags=['courses'])
async def add_student_to_course(course_id: int, student_id: int, db: Session = Depends(get_my_db), current_user: UserModel = Depends(admin_required)):
    course = db.query(CourseModel).filter(CourseModel.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    student = db.query(UserModel).filter(UserModel.id == student_id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if student.role != UserRole.student:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only students can be added to a course")
    if student in course.students:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student is already enrolled in this course")
    course.students.append(student)
    db.commit()
    return {"message": f"Student {student.username} successfully added to course {course.name}"}

@api.get("/courses", tags=['courses'], response_model=List[CourseResponseSchema])
async def get_courses(db: Session = Depends(get_my_db)):
    courses = db.query(CourseModel).all()
    return courses

@api.get("/courses/{course_id}", tags=['courses'], response_model=CourseDetailResponseSchema)
async def get_course(course_id: int, db: Session = Depends(get_my_db)):
    course = db.query(CourseModel).filter(CourseModel.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course

@api.delete("/courses/{course_id}", tags=['courses'])
async def delete_course(course_id: int, db: Session = Depends(get_my_db), current_user: UserModel = Depends(teacher_required)):
    course = db.query(CourseModel).filter(CourseModel.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    db.delete(course)
    db.commit()
    return {"message": "Course deleted successfully"}

@api.post("/attendance", tags=['attendance'])
async def create_attendance_record(att_data: AttendanceCreateSchema, db: Session = Depends(get_my_db), current_user: UserModel = Depends(teacher_required)):
    student = db.query(UserModel).filter(UserModel.id == att_data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    course = db.query(CourseModel).filter(CourseModel.id == att_data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    new_record = AttendanceModel(**att_data.model_dump())
    db.add(new_record)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance record for this student on this date already exists.")
    return {"message": "Attendance record created successfully"}

@api.get("/attendance/course/{course_id}", tags=['attendance'], response_model=List[AttendanceDetailResponseSchema])
async def get_attendance_for_course(course_id: int, db: Session = Depends(get_my_db)):
    records = db.query(AttendanceModel).filter(AttendanceModel.course_id == course_id).all()
    if not records:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No attendance records for this course")
    return records

@api.delete("/attendance/{record_id}", tags=['attendance'])
async def delete_attendance_record(record_id: int, db: Session = Depends(get_my_db), current_user: UserModel = Depends(teacher_required)):
    record = db.query(AttendanceModel).filter(AttendanceModel.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    db.delete(record)
    db.commit()
    return {"message": "Attendance record deleted successfully"}