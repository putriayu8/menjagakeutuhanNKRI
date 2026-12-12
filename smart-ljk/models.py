from pydantic import BaseModel,Field
from typing import Optional
class ExamIn(BaseModel):
 name:str=Field(min_length=2,max_length=160)
 subject:str=Field(min_length=2,max_length=100)
 exam_date:Optional[str]=None
 question_count:int=Field(ge=1,le=200)
 template:dict={}
 sensitivity:float=Field(default=.18,ge=.01,le=.8)
class UserIn(BaseModel):
 username:str=Field(min_length=3,max_length=60)
 password:str=Field(min_length=10)
 role:str="guru"
