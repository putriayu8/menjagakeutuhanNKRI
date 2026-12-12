import sqlite3
from pathlib import Path
DB_PATH=Path(__file__).parent/"smart_ljk.db"
def db(sql,params=(),one=False):
 c=sqlite3.connect(DB_PATH);c.row_factory=sqlite3.Row
 try:
  x=c.execute(sql,params)
  if sql.lstrip().upper().startswith(("SELECT","PRAGMA")):
   r=x.fetchall();return dict(r[0]) if one and r else (None if one else [dict(y) for y in r])
  c.commit();return x.lastrowid
 finally:c.close()
def init_db():
 c=sqlite3.connect(DB_PATH);c.executescript("""
 CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL,active INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS exams(id INTEGER PRIMARY KEY,name TEXT,subject TEXT,exam_date TEXT,question_count INTEGER,template_json TEXT DEFAULT '{}',sensitivity REAL DEFAULT .18);
 CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY,name TEXT,nisn TEXT,class_name TEXT);
 CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY,exam_id INTEGER REFERENCES exams(id),number INTEGER,type TEXT,options_json TEXT,answer_key TEXT,rubric_json TEXT,UNIQUE(exam_id,number));
 CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY,exam_id INTEGER REFERENCES exams(id),student_id INTEGER REFERENCES students(id),answers_json TEXT,score_json TEXT,total REAL,max_score REAL,created_by INTEGER REFERENCES users(id),created_at TEXT DEFAULT CURRENT_TIMESTAMP,source_filename TEXT DEFAULT '',upload_order INTEGER);
 """)
 cols={r[1] for r in c.execute("PRAGMA table_info(results)")}
 if "source_filename" not in cols:c.execute("ALTER TABLE results ADD COLUMN source_filename TEXT DEFAULT ''")
 if "upload_order" not in cols:c.execute("ALTER TABLE results ADD COLUMN upload_order INTEGER")
 c.commit();c.close()
