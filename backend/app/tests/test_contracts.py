import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.core import security
from app.models import Account, AuctionPrice, AuthSession, Client, CustomerOrder, InventoryLot, OrderLine
from app.models import PriceContract, PriceContractLine, Product, RefreshToken, Setting
from app.models.price_forecast import PriceForecast
from app.schemas.user import LoginRequest
from app.tests import test_clients as http_fixture
from app.tests import test_price_contract_calculation as db_fixture

DAY = date(2026, 10, 30)
DRAFT = "\ucd08\uc548"
CONFIRMED = "\ud655\uc815"
NAME = "\ud14c\uc2a4\ud2b8"
ADMIN = "/api/admin/contracts"
USER = "/api/user/contract"


@unittest.skipUnless(os.environ.get("FRESHFLOW_CONTRACT_MYSQL_TEST") == "1", "isolated MySQL not requested")
class ContractAPITest(db_fixture.IsolatedContractMySQL, unittest.TestCase):
    http = http_fixture.ClientAPITest.http
    http_login = http_fixture.ClientAPITest.http_login
    refresh_cookie = http_fixture.ClientAPITest.refresh_cookie
    assert_http_error = http_fixture.ClientAPITest.assert_http_error

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.enterClassContext(patch.object(security, "JWT_SECRET_KEY", os.urandom(32)))
        with cls.test_engine.begin() as db:
            for model in (Setting, InventoryLot, PriceForecast, PriceContractLine, CustomerOrder, OrderLine, AuthSession, RefreshToken):
                model.__table__.create(db)
        cls.sessions = sessionmaker(cls.test_engine, autoflush=False)
        cls.password = "isolated-contract-api-fixture"
        cls.digest = security.hash_password(cls.password)
        with cls.sessions.begin() as db:
            db.add(Setting(id=1, base_date=DAY, contract_start=date(2023, 11, 6)))
            for n in range(1, 6):
                db.add(Product(item_code=f"T_{n:03}", kind_code="00", item_name=NAME, kind_name=NAME,
                               category="Test", unit="kg", shelf_days=7, market="Test", rank_code="01"))
            db.flush()
            for key in ("T_003", "T_004"):
                db.add(AuctionPrice(item_code=key, kind_code="00", price_date=DAY, price=2000))
            db.add(PriceForecast(base_date=DAY, item_code="T_003", kind_code="00", pred_price=3000,
                                 buffer_rate=Decimal(".10"), use_model=0, volatile=1, model_version="test"))

    def setUp(self):
        suffix = uuid4().hex[:6]
        self.client = "T_C" + suffix
        self.other_client = "T_O" + suffix
        self.admin = "T_A" + suffix
        self.user = "T_U" + suffix
        self.other_user = "T_V" + suffix
        self.contract = "T_CT" + suffix
        self.draft = "T_DR" + suffix
        self.future = "T_FU" + suffix
        self.meta = f"{ADMIN}/{self.contract}"
        with self.sessions.begin() as db:
            db.get(Setting, 1).base_date = DAY
            for key in (self.client, self.other_client):
                db.add(Client(client_id=key, name=NAME, manager=NAME, phone="0", address=NAME,
                              margin_adj=Decimal(".03"), created_date=DAY))
            db.flush()
            for key, client, role in ((self.admin, None, "admin"), (self.user, self.client, "user"),
                                      (self.other_user, self.other_client, "user")):
                db.add(Account(account_id=key, login_id=key.lower(), password_hash=self.digest,
                               name=NAME, role=role, client_id=client))
            db.flush()
            for key, client, start, end, status in (
                (self.contract, self.client, DAY-timedelta(days=2), DAY+timedelta(days=1), CONFIRMED),
                (self.draft, self.other_client, DAY, DAY, DRAFT),
                (self.future, self.client, DAY+timedelta(days=2), DAY+timedelta(days=3), DRAFT),
            ):
                db.add(PriceContract(contract_id=key, client_id=client, start_date=start, end_date=end, status=status,
                                     confirmed_by=self.admin if status == CONFIRMED else None,
                                     confirmed_at=datetime(2026,10,28) if status == CONFIRMED else None))
            db.flush()
            for key, item, delta, price, active in (
                (self.contract, "T_001", -2, 2100, 1), (self.contract, "T_001", -1, 2200, 1),
                (self.contract, "T_001", 1, 2700, 1), (self.contract, "T_002", -2, 2000, 1),
                (self.contract, "T_002", -1, 2000, 0), (self.future, "T_001", 2, 2000, 1),
            ):
                db.add(PriceContractLine(contract_id=key, item_code=item, kind_code="00",
                                         valid_from=DAY+timedelta(days=delta), recent_price=1800,
                                         buffer_rate=Decimal(".05"), base_cost=1850, suggested_price=2400,
                                         unit_price=price, volatile=1, is_active=active))
            self.order = "T_ORD" + suffix
            db.add(CustomerOrder(order_id=self.order, client_id=self.client, contract_id=self.contract,
                                 order_date=DAY, status="\uc811\uc218"))
            db.flush()
            db.add(OrderLine(order_id=self.order, line_no=1, item_code="T_001", kind_code="00",
                             qty=2, unit_price=2200, amount=4400))
        self.admin_token = self.login(self.admin)
        self.user_token = self.login(self.user)

    def login(self, key):
        return self.http_login(LoginRequest(login_id=key.lower(), password=self.password))[0]["access_token"]

    def read(self, path, token=None):
        status, _, raw = self.http("GET", path, token=token or self.admin_token)
        self.assertEqual(status, 200)
        return json.loads(raw)

    def post(self, item="T_001", path=None, **data):
        return self.http("POST", (path or self.meta) + "/changes", token=self.admin_token,
                         body={"item_code": item, "kind_code": "00", **data})

    def change(self, **kwargs):
        status, _, raw = self.post(**kwargs)
        self.assertEqual(status, 200)
        return json.loads(raw)

    def test_user_current_contract_boundaries_and_visibility(self):
        self.assert_http_error(self.http("GET", USER), 401, "UNAUTHORIZED")
        self.assert_http_error(self.http("GET", USER, token=self.admin_token), 403, "FORBIDDEN")
        result = self.read(USER, self.user_token)
        self.assertEqual(result["contract_id"], self.contract)
        self.assertEqual([(row["item_code"], row["unit_price"]) for row in result["items"]], [("T_001", 2200)])
        self.assertEqual(set(result["items"][0]), {"item_code","kind_code","item_name","kind_name","category","unit_price"})
        self.assertEqual(self.read(USER, self.login(self.other_user))["items"], [])
        self.assertIsNone(self.read(USER, self.login(self.other_user))["contract_id"])
        for delta, expected in ((-3, None), (-2, self.contract), (1, self.contract), (2, None)):
            with self.sessions.begin() as db:
                db.get(Setting, 1).base_date = DAY + timedelta(days=delta)
            self.assertEqual(self.read(USER, self.user_token)["contract_id"], expected)

    def test_admin_list_filters_and_detail_history(self):
        from urllib.parse import urlencode
        for path in (ADMIN, self.meta):
            self.assert_http_error(self.http("GET", path, token=self.user_token), 403, "FORBIDDEN")
        self.assert_http_error(self.http("GET", ADMIN + "/missing", token=self.admin_token), 404, "NOT_FOUND")
        for filters, expected in (
            ({"client_id":self.client}, {self.contract,self.future}),
            ({"client_id":self.client,"status":CONFIRMED}, {self.contract}),
            ({"client_id":self.client,"date":"2026-10-28"}, {self.contract}),
            ({"client_id":self.client,"date":"2026-10-31","status":CONFIRMED}, {self.contract}),
            ({"client_id":self.client,"date":"2026-11-01","status":CONFIRMED}, set()),
        ):
            self.assertEqual({r["contract_id"] for r in self.read(ADMIN+"?"+urlencode(filters))}, expected)
        detail = self.read(self.meta)
        self.assertEqual(detail["margin"], .28)
        self.assertEqual([(r["item_code"],r["valid_from"],r["unit_price"],r["current"]) for r in detail["lines"]], [
            ("T_001","2026-10-28",2100,False), ("T_001","2026-10-29",2200,True), ("T_001","2026-10-31",2700,False),
            ("T_002","2026-10-28",2000,False), ("T_002","2026-10-29",2000,True),
        ])
        self.assertTrue(all(r["pred_price"] is None for r in detail["lines"]))
        self.assertTrue(self.read(f"{ADMIN}/{self.future}")["lines"][0]["current"])

    def test_changes_copy_basis_stop_and_preserve_history(self):
        first = self.change(unit_price=2600, reason="price")
        self.assertEqual((first["valid_from"],first["recent_price"],first["base_cost"],first["suggested_price"],
                          first["unit_price"],first["changed_by"]), (str(DAY),1800,1850,2400,2600,self.admin))
        again = self.change(unit_price=2550, reason="replace today")
        self.assertEqual(again["unit_price"],2550)
        stop = self.change(is_active=0, reason="stop")
        self.assertEqual((stop["unit_price"],stop["is_active"]),(2550,0))
        self.assertEqual(self.read(USER,self.user_token)["items"],[])
        self.assertEqual([r["unit_price"] for r in self.read(self.meta)["lines"] if r["item_code"]=="T_001"],
                         [2100,2200,2550,2700])
        with self.sessions() as db:
            order_line = db.get(OrderLine, (self.order, 1))
            self.assertEqual((order_line.unit_price, order_line.amount), (2200, 4400))
            order = db.get(CustomerOrder,self.order)
            self.assertEqual((order.order_date,order.contract_id,order.status),(DAY,self.contract,"\uc811\uc218"))

    def test_add_item_missing_forecast_and_validation(self):
        line = self.change(item="T_003", reason="add")
        self.assertIsNone(line["pred_price"])
        self.assertEqual((line["suggested_price"],line["unit_price"],line["volatile"]),(2690,2690,1))
        before = self.read(self.meta)
        self.assert_http_error(self.post(item="T_004", reason="missing forecast"),503,"CONTRACT_RECOMMENDATION_UNAVAILABLE")
        self.assertEqual(self.read(self.meta),before)
        self.assert_http_error(self.post(item="T_005", reason="not sellable"),400,"NOT_IN_CONTRACT")
        for data in ({"unit_price":2300},{"unit_price":2300,"reason":" "},{"unit_price":2300,"reason":"x"*201},
                     {"unit_price":0,"reason":"test"},{"unit_price":True,"reason":"test"},
                     {"unit_price":2_147_483_648,"reason":"test"}):
            self.assertEqual(self.post(**data)[0],422)
        self.assertEqual(self.post(unit_price=2300,is_active=0,reason="conflict")[0],400)
        self.assertEqual(self.post(item="T_002",unit_price=2300,reason="reactivation")[0],409)
        self.assertEqual(self.post(is_active=1,reason="unsupported")[0],422)
        self.assert_http_error(self.http("POST", self.meta + "/changes", token=self.user_token,
            body={"item_code":"T_001","kind_code":"00","reason":"denied","unit_price":2300}),403,"FORBIDDEN")
        self.assertEqual(self.post(path=f"{ADMIN}/{self.future}",unit_price=2300,reason="draft")[0],409)
        with self.sessions.begin() as db:
            db.get(Setting,1).base_date = DAY + timedelta(days=2)
        self.assertEqual(self.post(unit_price=2300,reason="expired")[0],409)

    def test_concurrent_same_day_changes(self):
        barrier = Barrier(2, timeout=10)

        def update(price):
            from app.schemas.price_contract import ContractChange
            from app.services.price_contract_service import change_contract
            with self.test_engine.connect() as db:
                connection_id = db.exec_driver_sql("SELECT CONNECTION_ID()").scalar_one()
                db.rollback()
                barrier.wait()
                result = change_contract(sessionmaker(db,autoflush=False),self.contract,
                                         ContractChange(item_code="T_001",kind_code="00",unit_price=price,reason="parallel"),
                                         self.admin)
                return connection_id,result.unit_price

        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(update,(2350,2450))
        self.assertNotEqual(first[0],second[0])
        self.assertEqual({first[1],second[1]},{2350,2450})
        with self.sessions() as db:
            stmt = select(func.count()).select_from(PriceContractLine).where(
                PriceContractLine.contract_id==self.contract,PriceContractLine.item_code=="T_001",
                PriceContractLine.valid_from==DAY,
            )
            self.assertEqual(db.scalar(stmt),1)

    def test_openapi_contract_routes(self):
        from app.main import app
        spec = app.openapi()
        for path, method in ((USER,"get"), (ADMIN,"get"), (ADMIN+"/{contract_id}","get"),
                             (ADMIN+"/{contract_id}/changes","post")):
            self.assertTrue(spec["paths"][path][method]["security"])
        request = spec["components"]["schemas"]["ContractChange"]
        self.assertIn("reason",request["required"])
        self.assertNotIn("unit_price",request["required"])
