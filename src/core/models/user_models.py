from pydantic import BaseModel, EmailStr
from typing import Optional

class User(BaseModel):
    email: EmailStr
    password: str
    display_name: Optional[str] = None
    is_active: bool = True
    is_admin: bool = False