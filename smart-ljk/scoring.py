import ast,operator
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.USub:operator.neg}
def safe_formula(expr,v):
 def f(n):
  if isinstance(n,ast.Expression):return f(n.body)
  if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)):return n.value
  if isinstance(n,ast.Name) and n.id in v:return v[n.id]
  if isinstance(n,ast.BinOp) and type(n.op) in OPS:return OPS[type(n.op)](f(n.left),f(n.right))
  if isinstance(n,ast.UnaryOp) and type(n.op) in OPS:return OPS[type(n.op)](f(n.operand))
  raise ValueError("Rumus hanya mendukung variabel dan operator aritmetika dasar.")
 return f(ast.parse(expr,mode="eval"))
def score_one(q,a):
 r=q["rubric"];key=set(q["answer_key"]);chosen=set(a or []);mx=float(r.get("max_score",1));correct=float(r.get("correct_value",mx));wrong=float(r.get("wrong_value",0));blank=float(r.get("blank_value",0));penalty=float(r.get("penalty",0));weight=float(r.get("weight",1))
 if not chosen:v=blank
 elif q["type"] in ("PG","BS"):v=correct if chosen==key else wrong
 else:
  mode=r.get("pgk_method","all_or_nothing");right=len(chosen&key);false=len(chosen-key);missing=len(key-chosen)
  if mode=="all_or_nothing":v=correct if chosen==key else wrong
  elif mode=="partial":v=right/max(1,len(key))*correct-false*penalty
  elif mode=="count":v=right*float(r.get("per_correct",correct/max(1,len(key))))-false*penalty
  elif mode=="custom":v=safe_formula(r.get("formula","benar*nilai_benar-salah*penalty"),{"benar":right,"salah":false,"kosong":missing,"nilai_benar":correct,"penalty":penalty,"maks":mx})
  else:raise ValueError("Metode PGK tidak dikenal.")
 return round(max(0,min(mx,v*weight)),4)
def score_exam(qs,answers):
 d=[];total=maximum=0
 for q,a in zip(qs,answers):
  v=score_one(q,a);m=float(q["rubric"].get("max_score",1))*float(q["rubric"].get("weight",1));d.append({"number":q["number"],"type":q["type"],"answer":a or [],"key":q["answer_key"],"score":v,"maximum":m});total+=v;maximum+=m
 return {"details":d,"total":round(min(total,maximum),4),"maximum":round(maximum,4),"percentage":round(100*total/maximum,2) if maximum else 0}
