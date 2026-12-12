from fastapi import FastAPI,Request,Depends,HTTPException,UploadFile,File,Form
from fastapi.responses import HTMLResponse,RedirectResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from pathlib import Path
import json,csv,io,os,uuid
from database import init_db,db
from auth import verify_user,seed_admin,hash_password
from scoring import score_exam
from omr import read_sheet
from models import ExamIn,UserIn
BASE=Path(__file__).parent;(BASE/"uploads").mkdir(exist_ok=True)
app=FastAPI(title="SMART LJK")
app.add_middleware(SessionMiddleware,secret_key=os.getenv("SESSION_SECRET","change-this-secret-before-deploy"),https_only=os.getenv("COOKIE_SECURE","0")=="1",same_site="lax")
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
templates=Jinja2Templates(directory=BASE/"templates")
@app.on_event("startup")
def startup(): init_db();seed_admin()
def user(request):
 u=request.session.get("user")
 if not u: raise HTTPException(401,"Silakan login.")
 return u
def admin(request):
 u=user(request)
 if u["role"]!="admin":raise HTTPException(403,"Khusus admin.")
 return u
@app.get("/",response_class=HTMLResponse)
def home(request:Request):
 if not request.session.get("user"):return RedirectResponse("/login")
 return templates.TemplateResponse("dashboard.html",{"request":request,"user":request.session["user"]})
@app.get("/login",response_class=HTMLResponse)
def login_page(request:Request):return templates.TemplateResponse("login.html",{"request":request})
@app.post("/login")
def login(request:Request,username:str=Form(...),password:str=Form(...)):
 r=db("SELECT * FROM users WHERE username=? AND active=1",(username,),one=True)
 if not r or not verify_user(password,r["password_hash"]):return templates.TemplateResponse("login.html",{"request":request,"error":"Login gagal."},status_code=401)
 request.session["user"]={"id":r["id"],"username":r["username"],"role":r["role"]};return RedirectResponse("/",303)
@app.post("/logout")
def logout(request:Request):request.session.clear();return RedirectResponse("/login",303)
@app.get("/api/summary")
def summary(u=Depends(user)):return {k:db("SELECT COUNT(*) n FROM "+t,one=True)["n"] for k,t in [("exams","exams"),("students","students"),("results","results")]}
@app.get("/api/exams")
def exams(u=Depends(user)):return db("SELECT * FROM exams ORDER BY id DESC")
def exam_data(i):
 e=db("SELECT * FROM exams WHERE id=?",(i,),one=True)
 if not e:raise HTTPException(404,"Ujian tidak ditemukan")
 e["template_json"]=json.loads(e["template_json"]);e["questions"]=db("SELECT * FROM questions WHERE exam_id=? ORDER BY number",(i,))
 for q in e["questions"]:
  q["options"]=json.loads(q["options_json"]);q["answer_key"]=json.loads(q["answer_key"]);q["rubric"]=json.loads(q["rubric_json"])
 return e
@app.get("/api/exams/{i}")
def get_exam(i:int,u=Depends(user)):return exam_data(i)
@app.post("/api/exams")
def create_exam(x:ExamIn,u=Depends(user)):
 i=db("INSERT INTO exams(name,subject,exam_date,question_count,template_json,sensitivity) VALUES(?,?,?,?,?,?)",(x.name,x.subject,x.exam_date,x.question_count,json.dumps(x.template),x.sensitivity));return {"id":i}
@app.put("/api/exams/{i}/template")
def template(i:int,p:dict,u=Depends(admin)):
 exam_data(i);db("UPDATE exams SET template_json=? WHERE id=?",(json.dumps(p),i));return {"message":"Template disimpan"}
@app.put("/api/exams/{i}/questions")
def questions(i:int,p:dict,u=Depends(user)):
 e=exam_data(i);items=p.get("questions",[])
 if len(items)!=e["question_count"]:raise HTTPException(400,"Jumlah kunci tidak sama dengan jumlah soal.")
 db("DELETE FROM questions WHERE exam_id=?",(i,))
 for n,q in enumerate(items,1):
  if q.get("type") not in ("PG","PGK","BS") or not q.get("answer_key"):raise HTTPException(400,"Jenis/kunci soal "+str(n)+" tidak valid.")
  db("INSERT INTO questions(exam_id,number,type,options_json,answer_key,rubric_json) VALUES(?,?,?,?,?,?)",(i,n,q["type"],json.dumps(q.get("options",["A","B","C","D"])),json.dumps(q["answer_key"]),json.dumps(q.get("rubric",{}))))
 return {"message":"Kunci dan rubrik tersimpan"}
@app.post("/api/users")
def add_user(x:UserIn,u=Depends(admin)):
 if x.role not in ("admin","guru"):raise HTTPException(400,"Role tidak valid.")
 db("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",(x.username,hash_password(x.password),x.role));return {"message":"Akun dibuat"}
@app.post("/api/scan/{i}")
async def scan(i:int,file:UploadFile=File(...),u=Depends(user)):
 if not file.filename.lower().endswith((".png",".jpg",".jpeg",".bmp",".tif",".tiff")):raise HTTPException(400,"Gunakan gambar PNG/JPG/TIFF. Konversi PDF per halaman.")
 raw=await file.read()
 if len(raw)>12*1024*1024:raise HTTPException(413,"Maksimal 12 MB.")
 e=exam_data(i);p=BASE/"uploads"/(uuid.uuid4().hex+Path(file.filename).suffix.lower());p.write_bytes(raw)
 try:d=read_sheet(str(p),e["template_json"],e["sensitivity"])
 except Exception as ex:p.unlink(missing_ok=True);raise HTTPException(422,"OMR gagal: "+str(ex))
 return {"scan_id":p.name,"detected":d,"notice":"Identitas masukkan manual; verifikasi jawaban sebelum simpan."}
@app.post("/api/results/{i}")
def save(i:int,p:dict,u=Depends(user)):
 e=exam_data(i);a=p.get("answers",[])
 if len(a)!=len(e["questions"]):raise HTTPException(400,"Jumlah jawaban tidak cocok.")
 s=score_exam(e["questions"],a);sid=db("INSERT INTO students(name,nisn,class_name) VALUES(?,?,?)",(p.get("name","").strip(),p.get("nisn","").strip(),p.get("class_name","").strip()))
 rid=db("INSERT INTO results(exam_id,student_id,answers_json,score_json,total,max_score,created_by) VALUES(?,?,?,?,?,?,?)",(i,sid,json.dumps(a),json.dumps(s["details"]),s["total"],s["maximum"],u["id"]));return {"id":rid,"score":s}
@app.get("/api/results")
def results(exam_id:int|None=None,q:str="",u=Depends(user)):
 sql="SELECT r.id,r.total,r.max_score,r.created_at,s.name,s.nisn,s.class_name,e.name exam_name,e.subject FROM results r JOIN students s ON s.id=r.student_id JOIN exams e ON e.id=r.exam_id WHERE 1=1";a=[]
 if exam_id:sql+=" AND e.id=?";a.append(exam_id)
 if q:sql+=" AND (s.name LIKE ? OR s.nisn LIKE ?)";a+=["%"+q+"%","%"+q+"%"]
 return db(sql+" ORDER BY r.total DESC",a)
@app.get("/api/export.csv")
def export(exam_id:int|None=None,u=Depends(user)):
 rows=results(exam_id=exam_id,u=u);out=io.StringIO();w=csv.DictWriter(out,fieldnames=list(rows[0]) if rows else ["name","nisn","class_name","total"]);w.writeheader();w.writerows(rows)
 return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=rekap-smart-ljk.csv"})
@app.get("/api/config")
def config(u=Depends(user)):return {"school":"SMP NEGERI 1 MOJOSARI","app":"SMART LJK","roles":["admin","guru"]}
