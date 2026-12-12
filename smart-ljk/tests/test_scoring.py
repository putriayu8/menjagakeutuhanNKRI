from scoring import score_one,score_exam
def q(t,k,r=None):return {"number":1,"type":t,"answer_key":k,"rubric":r or {"max_score":4,"correct_value":4}}
def test_pg_and_bs():
 assert score_one(q("PG",["A"]),["A"])==4
 assert score_one(q("PG",["A"]),["B"])==0
 assert score_one(q("BS",["B"]),["B"])==4
def test_pgk_partial():
 assert score_one(q("PGK",["A","B"],{"max_score":4,"correct_value":4,"pgk_method":"partial"}),["A"])==2
def test_pgk_penalty():
 assert score_one(q("PGK",["A","B"],{"max_score":4,"correct_value":4,"pgk_method":"count","per_correct":2,"penalty":1}),["A","C"])==1
def test_custom_formula():
 assert score_one(q("PGK",["A","B"],{"max_score":4,"correct_value":4,"pgk_method":"custom","formula":"benar*2-salah"}),["A","C"])==1
def test_blank_and_maximum():
 assert score_one(q("PG",["A"]),[])==0
 assert score_exam([q("PG",["A"])],[["A"]])["percentage"]==100
