import os,hashlib,hmac,secrets
from database import db
def hash_password(p):
 s=secrets.token_hex(16);d=hashlib.pbkdf2_hmac("sha256",p.encode(),s.encode(),310000).hex();return "pbkdf2_sha256$"+s+"$"+d
def verify_user(p,stored):
 try:
  _,s,d=stored.split("$");return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",p.encode(),s.encode(),310000).hex(),d)
 except Exception:return False
def seed_admin():
 if not db("SELECT id FROM users LIMIT 1",one=True):db("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",(os.getenv("ADMIN_USER","admin"),hash_password(os.getenv("ADMIN_PASSWORD","GantiPassword123!")),"admin"))
