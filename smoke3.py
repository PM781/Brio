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
db = SessionLocal(); seed.seed_reference(db); seed.seed_reference(db)   # second run must add nothing
db.add(User(name="A", phone="1", password_hash=hash_password("secret123"), role="admin")); db.commit(); db.close()
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)
H = {"Authorization": "Bearer " + c.post("/auth/login", json={"phone":"1","password":"secret123"}).json()["access_token"]}
mats = {m["name"]: m["id"] for m in c.get("/lookups/materials", headers=H).json()}
ents = c.get("/lookups/entities", headers=H).json()
veh = {v["vehicle_number"]: v["id"] for v in c.get("/lookups/vehicles", headers=H).json()}
print("machines seeded", len(veh), veh.get("CONE CRUSHER") is not None)
truck = c.post("/lookups/vehicles", headers=H, json={"vehicle_number":"KA1","vehicle_type":"truck"}).json()["id"]
def adj(**k): return c.post("/stock/adjustments", headers=H, json=k)
def prod(**k): return c.post("/production/", headers=H, json=k)
def tick(n, mat, d, empty, loaded, direction):
    r = c.post("/tickets/", headers=H, json={"ticket_number":n,"vehicle_id":truck,"material_id":mats[mat],"entity_id":ents[0]["id"],
        "direction":direction,"empty_weight":empty,"loaded_weight":loaded,"load_weight_time":f"{d}T10:00:00+05:30"}); assert r.status_code==201, r.text
print("opening 20mm", adj(date="2026-11-01", material_id=mats["20 MM"], kind="opening", tonnes="100").status_code)
print("opening boulders", adj(date="2026-11-01", material_id=mats["Boulders"], kind="opening", tonnes="500").status_code)
print("neg opening rejected", adj(date="2026-11-01", material_id=mats["20 MM"], kind="opening", tonnes="-5").status_code)
print("zero rejected", adj(date="2026-11-01", material_id=mats["20 MM"], kind="correction", tonnes="0").status_code)
w = adj(date="2026-11-10", material_id=mats["20 MM"], kind="wastage", tonnes="3"); print("wastage", w.status_code, w.json()["tonnes"])
print("correction -2", adj(date="2026-11-10", material_id=mats["20 MM"], kind="correction", tonnes="-2").json()["tonnes"])
r = prod(date="2026-11-18", shift_label="Day", material_id=mats["20 MM"], machine_id=veh["CONE CRUSHER"], tonnes="80", remarks="x"); print("prod", r.status_code, r.json())
print("prod boulders (crushed)", prod(date="2026-11-18", shift_label="Day", material_id=mats["Boulders"], tonnes="150").status_code)
print("prod night", prod(date="2026-11-18", shift_label="Night", material_id=mats["20 MM"], tonnes="30").status_code)
print("prod zero", prod(date="2026-11-18", shift_label="Day", material_id=mats["20 MM"], tonnes="0").status_code, "bad shift", prod(date="2026-11-18", shift_label="Eve", material_id=mats["20 MM"], tonnes="5").status_code, "bad machine", prod(date="2026-11-18", shift_label="Day", material_id=mats["20 MM"], machine_id=9999, tonnes="5").status_code)
tick("o1","20 MM","2026-11-18",10000,50000,"outbound")   # 40 t out
tick("i1","Boulders","2026-11-17",10000,40000,"inbound") # 30 t in
tick("late","20 MM","2026-11-25",10000,20000,"outbound") # future: excluded from stock at 18 Nov
s = c.get("/stock/", headers=H, params={"on":"2026-11-18"}).json()
row = {m["material"]: m for m in s["materials"]}
print("20MM", row["20 MM"])   # 100 -2 -3 + 110 - 40 = 165
print("Boulders", row["Boulders"])  # 500 + 30 - 150 = 380
print("stock later date includes late ticket", {m["material"]:m["stock"] for m in c.get("/stock/", headers=H, params={"on":"2026-11-30"}).json()["materials"]}["20 MM"])  # 155
print("list prod", len(c.get("/production/", headers=H, params={"on":"2026-11-18"}).json()), "adjustments", len(c.get("/stock/adjustments", headers=H).json()))
d = c.get("/reports/summary", headers=H, params={"period":"daily","on":"2026-11-18"}).json()
print("summary", d["totals"]["tonnes_produced"], d["totals"]["tonnes_crushed"], d["production"])
m = c.get("/reports/summary", headers=H, params={"period":"weekly","on":"2026-11-18"}).json()
print("weekly trend produced", [t["produced"] for t in m["trend"] if t["produced"]])
print("no token", c.get("/stock/").status_code, c.get("/production/").status_code)
