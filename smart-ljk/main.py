from fastapi import FastAPI,Request,Depends,HTTPException,UploadFile,File,Form
from fastapi.responses import HTMLResponse,RedirectResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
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
def startup():init_db();seed_admin()
def user(request):
 u=request.session.get("user")
 if not u:raise HTTPException(401,"Silakan login.")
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
def scan_one(i,file,raw):
 e=exam_data(i);p=BASE/"uploads"/(uuid.uuid4().hex+Path(file.filename).suffix.lower());p.write_bytes(raw)
 try:d=read_sheet(str(p),e["template_json"],e["sensitivity"])
 except Exception as ex:p.unlink(missing_ok=True);return {"filename":file.filename,"ok":False,"error":str(ex)}
 return {"filename":file.filename,"ok":True,"scan_id":p.name,"detected":d,"notice":"Identitas diisi manual; periksa hasil OMR."}
@app.post("/api/scan/{i}")
async def scan(i:int,file:UploadFile=File(...),u=Depends(user)):
 if not file.filename.lower().endswith((".png",".jpg",".jpeg",".bmp",".tif",".tiff")):raise HTTPException(400,"Gunakan gambar PNG/JPG/TIFF.")
 raw=await file.read()
 if len(raw)>12*1024*1024:raise HTTPException(413,"Maksimal 12 MB per file.")
 return scan_one(i,file,raw)
@app.post("/api/scan-batch/{i}")
async def scan_batch(i:int,files:list[UploadFile]=File(...),u=Depends(user)):
 exam_data(i)
 if not files:raise HTTPException(400,"Pilih minimal satu file.")
 if len(files)>100:raise HTTPException(413,"Maksimal 100 LJK per pengiriman.")
 output=[]
 for index,f in enumerate(files,1):
  if not f.filename.lower().endswith((".png",".jpg",".jpeg",".bmp",".tif",".tiff")):
   output.append({"index":index,"filename":f.filename,"ok":False,"error":"Format file tidak didukung."});continue
  raw=await f.read()
  if len(raw)>12*1024*1024:
   output.append({"index":index,"filename":f.filename,"ok":False,"error":"Ukuran melebihi 12 MB."});continue
  item=scan_one(i,f,raw);item["index"]=index;output.append(item)
 return {"items":output,"order":"Sesuai urutan file yang dipilih/diunggah"}
@app.post("/api/results/{i}")
def save(i:int,p:dict,u=Depends(user)):
 e=exam_data(i);a=p.get("answers",[])
 if len(a)!=len(e["questions"]):raise HTTPException(400,"Jumlah jawaban tidak cocok.")
 name=str(p.get("name","")).strip()
 if not name:raise HTTPException(400,"Nama peserta wajib diisi.")
 s=score_exam(e["questions"],a);sid=db("INSERT INTO students(name,nisn,class_name) VALUES(?,?,?)",(name,str(p.get("nisn","")).strip(),str(p.get("class_name","")).strip()))
 rid=db("INSERT INTO results(exam_id,student_id,answers_json,score_json,total,max_score,created_by,source_filename,upload_order) VALUES(?,?,?,?,?,?,?,?,?)",(i,sid,json.dumps(a),json.dumps(s["details"]),s["total"],s["maximum"],u["id"],p.get("source_filename",""),p.get("upload_order")));return {"id":rid,"score":s}
@app.get("/api/results")
def results(exam_id:int|None=None,q:str="",u=Depends(user)):
 sql="SELECT r.id,r.total,r.max_score,r.created_at,r.source_filename,r.upload_order,s.name,s.nisn,s.class_name,e.name exam_name,e.subject FROM results r JOIN students s ON s.id=r.student_id JOIN exams e ON e.id=r.exam_id WHERE 1=1";a=[]
 if exam_id:sql+=" AND e.id=?";a.append(exam_id)
 if q:sql+=" AND (s.name LIKE ? OR s.nisn LIKE ?)";a+=["%"+q+"%","%"+q+"%"]
 return db(sql+" ORDER BY r.id ASC",a)
@app.get("/api/export.csv")
def export_csv(exam_id:int|None=None,u=Depends(user)):
 rows=results(exam_id=exam_id,u=u);out=io.StringIO();w=csv.DictWriter(out,fieldnames=list(rows[0]) if rows else ["name","nisn","class_name","total"]);w.writeheader();w.writerows(rows)
 return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=rekap-smart-ljk.csv"})
@app.get("/api/export.xlsx")
def export_xlsx(exam_id:int|None=None,u=Depends(user)):
 rows=results(exam_id=exam_id,u=u);wb=Workbook();ws=wb.active;ws.title="Hasil Koreksi"
 headers=["No. Urut","Nama Peserta","NISN","Kelas","Nama Ujian","Mata Pelajaran","Nama File","Nilai","Nilai Maksimal","Waktu Simpan"]
 ws.append(headers)
 for idx,r in enumerate(rows,1):ws.append([idx,r["name"],r["nisn"],r["class_name"],r["exam_name"],r["subject"],r["source_filename"],r["total"],r["max_score"],r["created_at"]])
 for cell in ws[1]:
  cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor="173B5E");cell.alignment=Alignment(horizontal="center")
 ws.freeze_panes="A2";ws.auto_filter.ref=ws.dimensions
 for col in ws.columns:
  width=min(max(max(len(str(c.value or "")) for c in col)+2,12),34);ws.column_dimensions[get_column_letter(col[0].column)].width=width
 data=io.BytesIO();wb.save(data);data.seek(0)
 return StreamingResponse(data,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=hasil-koreksi-smart-ljk.xlsx"})
@app.get("/api/config")
def config(u=Depends(user)):return {"school":"SMP NEGERI 1 MOJOSARI","app":"SMART LJK","roles":["admin","guru"]}
