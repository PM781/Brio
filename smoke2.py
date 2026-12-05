import os, sys, warnings
warnings.filterwarnings("ignore")
os.environ["DATABASE_URL"] = "sqlite:///t.db"
sys.path.insert(0, os.getcwd())
from app.db.base import Base
from app.db.session import engine, SessionLocal
Base.metadata.create_all(engine)
import seed
from app.models.user import User
from app.core.security import hash_password
db = SessionLocal(); seed.seed_reference(db)
db.add(User(name="A", phone="1", password_hash=hash_password("secret123"), role="admin")); db.commit(); db.close()
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)
H = {"Authorization": "Bearer " + c.post("/auth/login", json={"phone":"1","password":"secret123"}).json()["access_token"]}
ents = c.get("/lookups/entities", headers=H).json(); mats = {m["name"]: m["id"] for m in c.get("/lookups/materials", headers=H).json()}
cats = {x["name"]: x["id"] for x in c.get("/lookups/expense-categories", headers=H).json()}
v = c.post("/lookups/vehicles", headers=H, json={"vehicle_number":"KA1","vehicle_type":"truck"}).json()["id"]
def shift(d, l): return c.post("/lookups/shifts", headers=H, json={"date":d,"label":l}).json()["id"]
def ticket(n, d, hh, mat, direction, empty, loaded, amount, pay, sh):
    r = c.post("/tickets/", headers=H, json={"ticket_number":n,"vehicle_id":v,"material_id":mats[mat],"entity_id":ents[0]["id"],"shift_id":shift(d,sh),
        "direction":direction,"empty_weight":empty,"loaded_weight":loaded,"amount":amount,"payment_status":pay,"load_weight_time":f"{d}T{hh}:00:00+05:30"})
    assert r.status_code == 201, r.text
def exp(d, cat, amt):
    assert c.post("/expenses/", headers=H, json={"date":d,"category_id":cats[cat],"entity_id":ents[0]["id"],"amount":amt}).status_code == 201
# Mon 16 Nov .. Sun 22 Nov 2026 week; also Oct and a prior-year/half boundary
ticket("a1","2026-11-18","10","20 MM","outbound",12000,42000,21000,"paid","Day")        # 30 t
ticket("a2","2026-11-18","23","M Sand","outbound",12000,32000,10000,"credit","Night")   # 20 t
ticket("a3","2026-11-18","09","Boulders","inbound",12000,42210,None,None,"Day")         # 30.21 t
ticket("b1","2026-11-16","08","20 MM","outbound",10000,30000,15000,"paid","Day")        # 20 t (same week, other day)
ticket("c1","2026-11-30","08","20 MM","outbound",10000,20000,5000,"outstanding","Day") # 10 t (same month, other week)
ticket("d1","2026-10-31","23","20 MM","outbound",10000,15000,2500,"paid","Night")       # prev month, same half-year
ticket("e1","2026-03-05","08","40 MM","outbound",10000,25000,7500,"paid","Day")         # first half
exp("2026-11-18","Food",1000); exp("2026-11-18","Petrol",500); exp("2026-11-16","Food",300); exp("2026-10-31","Food",50)
def q(period, on): return c.get("/reports/summary", headers=H, params={"period":period,"on":on}).json()
d = q("daily","2026-11-18")
print("DAILY", d["label"], d["totals"])
print(" shifts", d["by_shift"]); print(" exp", d["expenses"]); print(" trend", d["trend"])
w = q("weekly","2026-11-18"); print("WEEKLY", w["label"], w["start"], w["end"], w["totals"]["tonnes_out"], w["totals"]["expenses"], len(w["trend"]), [t for t in w["trend"] if t["sales"] or t["expenses"]])
m = q("monthly","2026-11-18"); print("MONTHLY", m["label"], m["totals"]["tonnes_out"], m["totals"]["expenses"], len(m["trend"]))
h = q("half_yearly","2026-11-18"); print("HALF", h["label"], h["totals"]["tonnes_out"], h["totals"]["expenses"], len(h["trend"]))
h1 = q("half_yearly","2026-03-01"); print("H1", h1["label"], h1["totals"]["tonnes_out"])
y = q("annual","2026-11-18"); print("ANNUAL", y["label"], y["totals"], [t["label"] for t in y["trend"]][:3], len(y["trend"]))
print("default today ok", c.get("/reports/summary", headers=H).status_code, "bad period", c.get("/reports/summary", headers=H, params={"period":"x"}).status_code)
# ticket without a time gets stamped
r = c.post("/tickets/", headers=H, json={"ticket_number":"z","vehicle_id":v,"material_id":mats["20 MM"],"entity_id":ents[0]["id"],"direction":"outbound","empty_weight":1,"loaded_weight":2}).json()
print("stamped", r["load_weight_time"] is not None)
