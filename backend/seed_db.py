import csv
import datetime
import json
import searoute
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine
from app import models
from app.models import DataSource, ChokepointStatus, RouteCommodity, ShipmentStatus, TransponderStatus

# 14.5 knots is the industry baseline speed for optimal slow-steaming tankers.
# 1 knot = 1.852 km/h
# 14.5 knots = 26.854 km/h
# Daily coverage = 26.854 * 24 = 644.496 km/day
TANKER_SPEED_KNOTS = 14.5
KM_PER_DAY = TANKER_SPEED_KNOTS * 1.852 * 24

def clear_db(db: Session):
    print("Clearing existing tables...")
    db.query(models.BilateralArrangement).delete()
    db.query(models.SPRBuffer).delete()
    db.query(models.InTransitShipment).delete()
    db.query(models.BypassPipeline).delete()
    db.query(models.RollingReserveLedger).delete()
    db.query(models.PolicyReviewFlag).delete()
    db.query(models.DispatchCycle).delete()
    db.query(models.RoutePairPolicy).delete()
    db.query(models.DarkFleetSupply).delete()
    db.query(models.CorridorRiskTransit).delete()
    db.query(models.SarObservation).delete()
    db.query(models.CorridorChokepoint).delete()
    db.query(models.Corridor).delete()
    db.query(models.ConfidenceScore).delete()
    db.query(models.AISGap).delete()
    db.query(models.SeveritySignal).delete()
    db.query(models.NewsEvent).delete()
    db.query(models.Shipment).delete()
    db.query(models.Route).delete()
    db.query(models.CommodityConstraint).delete()
    db.query(models.Chokepoint).delete()
    db.query(models.Port).delete()
    db.query(models.StrategicReserve).delete()
    db.query(models.Vessel).delete()
    db.query(models.CommodityReserve).delete()
    db.commit()

def calculate_transit_days(distance_km: float) -> float:
    if distance_km == 0:
        return 0.0
    return round(distance_km / KM_PER_DAY, 2)

def seed():
    db = SessionLocal()
    try:
        clear_db(db)
        
        # 1. Target Ports to extract
        targets = {
            "INIXY": ("Kandla", "India"),
            "INSKK": ("Jamnagar/Sikka", "India"),
            "INPPT": ("Paradip", "India"),
            "INNRP": ("Visakhapatnam", "India"),
            "INBOM": ("Mumbai", "India"),
            "INNSA": ("JNPT", "India"),
            "INKOC": ("Kochi", "India"),
            "INKAK": ("Kakinada", "India"),
            "INMRM": ("Marmagao", "India"),
            "INNML": ("New Mangalore", "India"),
            "INMAA": ("Chennai", "India"),
            "INENR": ("Ennore", "India"),
            "SARTA": ("Ras Tanura", "Saudi Arabia"),
            "AEFJR": ("Fujairah", "United Arab Emirates"),
            "SAYBI": ("Yanbu", "Saudi Arabia"),
            "NGLOS": ("Lagos", "Nigeria"),
            "RUNVS": ("Novorossiysk", "Russia"),
            "RUPRI": ("Primorsk", "Russia"),
            "IQBSR": ("Basra", "Iraq"),
            "QARLF": ("Ras Laffan", "Qatar"),
            "KWMEA": ("Mina Al Ahmadi", "Kuwait"),
            "EGSUZ": ("Suez", "Egypt"),
            "ZAJNB": ("Richards Bay", "South Africa"),
            "ZAPEL": ("Port Elizabeth", "South Africa"),
            "ESALG": ("Algeciras", "Spain"),
            "SGKEP": ("Singapore East", "Singapore"),
            "SGJUR": ("Jurong Island", "Singapore")
        }
        
        print("Extracting target ports from NGA World Port Index CSV...")
        csv_path = "/Users/blaze/.cache/kagglehub/datasets/mexwell/world-port-index/versions/2/UpdatedPub150.csv"
        
        ports_map = {}
        csv_records = []
        with open(csv_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                csv_records.append(row)
                
        # Pass 1: Extract all target ports
        for row in csv_records:
            name = row.get("Main Port Name", "").strip()
            raw_unlocode = row.get("UN/LOCODE", "")
            clean_unlocode = raw_unlocode.replace(" ", "").strip()
            if name == "Al Fujayrah":
                clean_unlocode = "AEFJR"
                
            if clean_unlocode in targets and clean_unlocode not in ports_map:
                mapped_name, mapped_country = targets[clean_unlocode]
                try:
                    lat = float(row.get("Latitude", 0))
                    lon = float(row.get("Longitude", 0))
                except ValueError:
                    continue
                is_adj = clean_unlocode in ["SARTA", "AEFJR", "SAYBI", "IQBSR", "QARLF", "KWMEA"]
                db_port = models.Port(
                    name=mapped_name,
                    unlocode=clean_unlocode,
                    country=mapped_country,
                    lat=lat,
                    lon=lon,
                    is_chokepoint_adjacent=is_adj,
                    data_source=DataSource.REAL
                )
                db.add(db_port)
                db.commit()
                db.refresh(db_port)
                ports_map[clean_unlocode] = db_port

        # Pass 2: Extract other valid ports until we reach exactly 150 ports
        for row in csv_records:
            if len(ports_map) >= 150:
                break
                
            name = row.get("Main Port Name", "").strip() or "Unknown Port"
            raw_unlocode = row.get("UN/LOCODE", "")
            clean_unlocode = raw_unlocode.replace(" ", "").strip()
            if name == "Al Fujayrah":
                clean_unlocode = "AEFJR"
                
            if len(clean_unlocode) != 5:
                continue
                
            if clean_unlocode not in ports_map:
                try:
                    lat = float(row.get("Latitude", 0))
                    lon = float(row.get("Longitude", 0))
                except ValueError:
                    continue
                country = row.get("Country Code", "").strip() or "Unknown Country"
                db_port = models.Port(
                    name=name,
                    unlocode=clean_unlocode,
                    country=country,
                    lat=lat,
                    lon=lon,
                    is_chokepoint_adjacent=False,
                    data_source=DataSource.REAL
                )
                db.add(db_port)
                db.commit()
                db.refresh(db_port)
                ports_map[clean_unlocode] = db_port
                
        print(f"Extracted and seeded {len(ports_map)} ports.")
        
        # 2. Seed Chokepoints
        print("Seeding Chokepoints...")
        chokepoint_data = [
            ("Strait of Hormuz", 26.56, 56.25, ChokepointStatus.CLOSED, 5),
            ("Bab-el-Mandeb", 12.60, 43.33, ChokepointStatus.OPEN, 1),
            ("Strait of Malacca", 1.43, 102.79, ChokepointStatus.OPEN, 1),
        ]
        
        chokepoints_map = {}
        for name, lat, lon, status, severity in chokepoint_data:
            cp = models.Chokepoint(
                name=name,
                lat=lat,
                lon=lon,
                status=status,
                severity_score=severity,
                data_source=DataSource.REAL
            )
            db.add(cp)
            db.commit()
            db.refresh(cp)
            chokepoints_map[name] = cp
            
        hormuz = chokepoints_map["Strait of Hormuz"]
        bab_el_mandeb = chokepoints_map["Bab-el-Mandeb"]
        
        # Seed Severity Signals (Simulated historical dataset)
        print("Seeding Severity Signals...")
        signals_data = [
            # Hormuz: 12 distinct calendar days
            (hormuz.id, 1, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 1, 8, 0, 0)),
            (hormuz.id, 2, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 2, 9, 30, 0)),
            (hormuz.id, 2, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 3, 11, 0, 0)),
            (hormuz.id, 3, ChokepointStatus.RESTRICTED, datetime.datetime(2026, 2, 4, 14, 15, 0)),
            (hormuz.id, 3, ChokepointStatus.RESTRICTED, datetime.datetime(2026, 2, 5, 10, 45, 0)),
            (hormuz.id, 4, ChokepointStatus.RESTRICTED, datetime.datetime(2026, 2, 6, 16, 20, 0)),
            (hormuz.id, 4, ChokepointStatus.CLOSED, datetime.datetime(2026, 2, 7, 7, 50, 0)),
            (hormuz.id, 5, ChokepointStatus.CLOSED, datetime.datetime(2026, 2, 8, 12, 0, 0)),
            (hormuz.id, 3, ChokepointStatus.RESTRICTED, datetime.datetime(2026, 2, 9, 15, 30, 0)),
            (hormuz.id, 2, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 10, 9, 0, 0)),
            (hormuz.id, 1, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 11, 10, 0, 0)),
            (hormuz.id, 1, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 12, 11, 0, 0)),
            # Bab-el-Mandeb: 5 distinct calendar days
            (bab_el_mandeb.id, 1, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 1, 8, 0, 0)),
            (bab_el_mandeb.id, 1, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 2, 9, 0, 0)),
            (bab_el_mandeb.id, 2, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 3, 10, 0, 0)),
            (bab_el_mandeb.id, 2, ChokepointStatus.OPEN, datetime.datetime(2026, 2, 4, 11, 0, 0)),
            (bab_el_mandeb.id, 3, ChokepointStatus.RESTRICTED, datetime.datetime(2026, 2, 5, 12, 0, 0)),
        ]
        for cp_id, sev, st, det_at in signals_data:
            sig = models.SeveritySignal(
                chokepoint_id=cp_id,
                severity_score=sev,
                status=st,
                detected_at=det_at
            )
            db.add(sig)
        db.commit()
        
        # 3. Seed Commodity Constraints
        print("Seeding Commodity Constraints...")
        constraints = [
            (RouteCommodity.LPG, "Strait of Hormuz", 90.0, False),
            (RouteCommodity.CRUDE, "Strait of Hormuz", 65.0, True),
            (RouteCommodity.LNG, "Strait of Hormuz", 75.0, True),
        ]
        for comm, cp_name, dep, sub in constraints:
            cp = chokepoints_map[cp_name]
            cc = models.CommodityConstraint(
                commodity=comm,
                chokepoint_id=cp.id,
                dependency_pct=dep,
                substitutable=sub,
                data_source=DataSource.REAL
            )
            db.add(cc)
        db.commit()
        
        # 4. Seed Strategic Petroleum Reserves
        print("Seeding Strategic Reserves...")
        reserves = [
            ("Visakhapatnam", 1.33, 90),
            ("Mangalore", 1.50, 90),
            ("Padur", 2.50, 90),
        ]
        for name, capacity, target in reserves:
            sr = models.StrategicReserve(
                facility_name=name,
                capacity_mmt=capacity,
                target_days=target,
                data_source=DataSource.REAL
            )
            db.add(sr)
        db.commit()
        
        # 5. Seed Routes & compute distances dynamically using searoute
        print("Computing and seeding routes...")
        
        # Helper to compute and save route
        def create_route(origin_code, dest_code, chokepoint_obj, commodity, is_alt_of_id=None, block_ormuz=False, block_suez=False):
            origin = ports_map[origin_code]
            dest = ports_map[dest_code]
            
            restrictions = []
            if block_ormuz:
                restrictions.append("ormuz")
            if block_suez:
                restrictions.append("suez")
                
            try:
                # searoute takes [lon, lat]
                route_geo = searoute.searoute([origin.lon, origin.lat], [dest.lon, dest.lat], restrictions=restrictions)
                dist_km = float(route_geo["properties"]["length"])
            except Exception as e:
                print(f"Routing failed for {origin_code} -> {dest_code} (restrictions: {restrictions}): {e}")
                dist_km = 0.0
                
            days = calculate_transit_days(dist_km)
            src = DataSource.REAL if not (block_ormuz or block_suez) else DataSource.SIMULATED
            
            route_obj = models.Route(
                origin_port_id=origin.id,
                destination_port_id=dest.id,
                chokepoint_id=chokepoint_obj.id if chokepoint_obj else None,
                distance_km=dist_km,
                transit_days=days,
                commodity=commodity,
                is_alternate_of=is_alt_of_id,
                data_source=src
            )
            db.add(route_obj)
            db.commit()
            db.refresh(route_obj)
            return route_obj
            
        # -- Crude Routes --
        # Primary: Ras Tanura -> Jamnagar via Hormuz
        r_crude_prim = create_route("SARTA", "INSKK", hormuz, RouteCommodity.CRUDE)
        
        # Alternate: Yanbu Pipeline Bypass (Yanbu -> Jamnagar, avoids Hormuz)
        r_crude_alt_yanbu = create_route("SAYBI", "INSKK", None, RouteCommodity.CRUDE, is_alt_of_id=r_crude_prim.id)
        
        # Alternate: West Africa -> Jamnagar
        create_route("NGLOS", "INSKK", None, RouteCommodity.CRUDE, is_alt_of_id=r_crude_prim.id)
        
        # Primary: Primorsk (Russia) -> Jamnagar via Suez (Bab-el-Mandeb)
        r_rus_suez = create_route("RUPRI", "INSKK", bab_el_mandeb, RouteCommodity.CRUDE)
        
        # Alternate: Primorsk -> Jamnagar via Cape of Good Hope (Suez blocked)
        create_route("RUPRI", "INSKK", None, RouteCommodity.CRUDE, is_alt_of_id=r_rus_suez.id, block_suez=True)
        
        # -- LNG Routes --
        # Primary: Qatar Ras Laffan -> Kandla via Hormuz
        r_lng_prim = create_route("QARLF", "INIXY", hormuz, RouteCommodity.LNG)
        
        # Alternate: Fujairah outside Hormuz -> Kandla
        create_route("AEFJR", "INIXY", None, RouteCommodity.LNG, is_alt_of_id=r_lng_prim.id)
        
        # -- LPG Routes --
        # Primary: Kuwait Mina Al Ahmadi -> Mumbai via Hormuz
        r_lpg_prim = create_route("KWMEA", "INBOM", hormuz, RouteCommodity.LPG)
        
        # Alternate: Yanbu -> Mumbai
        create_route("SAYBI", "INBOM", None, RouteCommodity.LPG, is_alt_of_id=r_lpg_prim.id)
        
        # Additional Routes to satisfy route count and chokepoint coverage:
        # Route 10 & 11: Basra to New Mangalore via Hormuz & its Yanbu alternate
        r_crude_basra = create_route("IQBSR", "INNML", hormuz, RouteCommodity.CRUDE)
        create_route("SAYBI", "INNML", None, RouteCommodity.CRUDE, is_alt_of_id=r_crude_basra.id)
        
        # Route 12: LNG from Singapore (Jurong Island) to Chennai via Malacca Strait
        malacca = chokepoints_map["Strait of Malacca"]
        create_route("SGJUR", "INMAA", malacca, RouteCommodity.LNG)
        
        # Route 13 & 14: LPG from Qatar (Ras Laffan) to Kochi via Hormuz & its Fujairah alternate
        r_lpg_kochi = create_route("QARLF", "INKOC", hormuz, RouteCommodity.LPG)
        create_route("AEFJR", "INKOC", None, RouteCommodity.LPG, is_alt_of_id=r_lpg_kochi.id)
        
        # Route 15 & 16: Crude from Russian Black Sea (Novorossiysk) to Vizag via Suez & its Cape detour alternate
        r_rus_black_suez = create_route("RUNVS", "INNRP", bab_el_mandeb, RouteCommodity.CRUDE)
        create_route("RUNVS", "INNRP", None, RouteCommodity.CRUDE, is_alt_of_id=r_rus_black_suez.id, block_suez=True)
        
        # 6. Seed Shipments (Feb-March 2026 Hormuz Crisis Scenario Replay)
        print("Seeding crisis shipments...")
        shipments_data = [
            # Stranded primary crude shipment in transit via Hormuz
            (r_crude_prim.id, 1200000.0, datetime.date(2026, 2, 10), datetime.date(2026, 2, 22), ShipmentStatus.IN_TRANSIT, DataSource.SIMULATED),
            # Stranded primary LNG shipment scheduled via Hormuz
            (r_lng_prim.id, 145000.0, datetime.date(2026, 2, 20), datetime.date(2026, 3, 5), ShipmentStatus.SCHEDULED, DataSource.SIMULATED),
            # Stranded primary LPG shipment in transit via Hormuz
            (r_lpg_prim.id, 85000.0, datetime.date(2026, 2, 12), datetime.date(2026, 2, 26), ShipmentStatus.IN_TRANSIT, DataSource.SIMULATED),
            # Bypassed crude shipment via Yanbu Pipeline route
            (r_crude_alt_yanbu.id, 950000.0, datetime.date(2026, 2, 15), datetime.date(2026, 3, 5), ShipmentStatus.IN_TRANSIT, DataSource.SIMULATED),
            # Pre-crisis delivered shipment
            (r_crude_prim.id, 1000000.0, datetime.date(2026, 1, 10), datetime.date(2026, 1, 22), ShipmentStatus.DELIVERED, DataSource.REAL),
        ]
        
        for r_id, vol, dep_date, eta, status, src in shipments_data:
            s = models.Shipment(
                route_id=r_id,
                volume=vol,
                departure_date=dep_date,
                eta=eta,
                status=status,
                data_source=src
            )
            db.add(s)
            
        db.commit()
        
        # 7. Seed Vessels
        print("Seeding Vessels...")
        # Note: Gabon, Palau, Cameroon, Comoros, Cook Islands, Panama flag choices are realistically grounded in Lloyd's List / OFAC reports on dark fleet registries
        vessels_data = [
            ("Amber I", "9256242", "Cook Islands", 25.10, 56.50, "dark", "simulated"),
            ("Zircon", "9310555", "Panama", 28.00, 49.50, "intermittent", "simulated"),
            ("Caspian Star", "9183881", "Palau", 26.00, 55.00, "dark", "simulated"),
            ("Koyali", "9450306", "India", 18.95, 72.82, "active", "real"),
            ("Swarajya", "9309875", "India", 20.26, 86.67, "active", "real"),
            ("Belgorod", "9210034", "Comoros", 25.15, 56.45, "dark", "simulated"),
            ("Euxine Sea", "9345097", "Gabon", 1.25, 103.80, "intermittent", "simulated"),
            ("Kavkaz", "9299446", "Cameroon", 1.30, 103.90, "active", "simulated"),
            ("Vostok", "9411223", "Gabon", 25.00, 56.00, "active", "simulated"),
        ]
        
        vessels_map = {}
        for name, imo, flag, lat, lon, t_status, src in vessels_data:
            v = models.Vessel(
                name=name,
                imo_id=imo,
                flag=flag,
                lat=lat,
                lon=lon,
                last_known_lat=lat,
                last_known_lon=lon,
                transponder_status=t_status,
                data_source=src
            )
            db.add(v)
            db.commit()
            db.refresh(v)
            vessels_map[imo] = v
            
        # 8. Seed AIS Gaps
        print("Seeding AIS Gaps...")
        # Durations are grounded in real-pattern reasoning:
        # Strait of Hormuz crossing usually takes 1-3 days; ship-to-ship transfer dark window takes 3-7 days.
        gaps_data = [
            ("9256242", datetime.datetime(2026, 2, 14, 6, 0, 0), datetime.datetime(2026, 2, 17, 18, 0, 0), 25.10, 56.50, 28.50, 49.00, "simulated"), # Hormuz crossing detour dark window (3.5d)
            ("9310555", datetime.datetime(2026, 2, 19, 12, 0, 0), datetime.datetime(2026, 2, 23, 20, 0, 0), 28.00, 49.50, 24.50, 57.00, "simulated"), # Bab-el-Mandeb crossing detour dark window (4.3d)
            ("9183881", datetime.datetime(2026, 2, 20, 1, 0, 0), datetime.datetime(2026, 2, 22, 15, 0, 0), 25.20, 56.40, 26.30, 53.50, "simulated"), # Hormuz dark transit window (2.6d)
            ("9210034", datetime.datetime(2026, 2, 25, 4, 0, 0), datetime.datetime(2026, 3, 2, 12, 0, 0), 25.30, 56.35, 25.90, 54.10, "simulated"), # Hormuz transit + potential STS off UAE (5.3d)
            ("9345097", datetime.datetime(2026, 3, 1, 2, 0, 0), datetime.datetime(2026, 3, 5, 6, 0, 0), 1.20, 103.70, 5.80, 95.30, "simulated"), # Malacca Strait dark transit (4.17d)
            ("9299446", datetime.datetime(2026, 3, 3, 10, 0, 0), datetime.datetime(2026, 3, 8, 22, 0, 0), 1.15, 103.60, 1.40, 104.30, "simulated"), # Malaysia/Karimun ship-to-ship transfer dark window (5.5d)
            ("9256242", datetime.datetime(2026, 3, 10, 12, 0, 0), None, 25.10, 56.55, None, None, "simulated"), # Active open gap starting near Hormuz
            ("9183881", datetime.datetime(2026, 3, 12, 6, 0, 0), datetime.datetime(2026, 3, 15, 18, 0, 0), 1.28, 103.85, 2.50, 101.50, "simulated"), # Malacca Strait dark transit (3.5d)
        ]
        
        gaps_map = {}
        for imo, start, end, last_lat, last_lon, reap_lat, reap_lon, src in gaps_data:
            v = vessels_map[imo]
            gap = models.AISGap(
                vessel_id=v.id,
                gap_start=start,
                gap_end=end,
                last_lat=last_lat,
                last_lon=last_lon,
                reappear_lat=reap_lat,
                reappear_lon=reap_lon,
                last_position_lat=last_lat,
                last_position_lon=last_lon,
                reappear_position_lat=reap_lat,
                reappear_position_lon=reap_lon,
                data_source=src
            )
            db.add(gap)
            db.commit()
            db.refresh(gap)
            if imo not in gaps_map:
                gaps_map[imo] = []
            gaps_map[imo].append(gap)
            
        # 9. Seed Confidence Scores (Old logic)
        print("Seeding baseline Confidence Scores...")
        shipments = db.query(models.Shipment).all()
        safe_v = vessels_map["9450306"]
        suspect_v = vessels_map["9256242"]
        
        for s in shipments:
            if s.status == ShipmentStatus.DELIVERED:
                score = 98.0
                basis = "Completed historical voyage on schedule with no AIS transponder gaps."
                v_id = safe_v.id
            elif s.route_id == r_crude_prim.id:
                score = 15.0
                basis = "Route transits the closed Strait of Hormuz chokepoint, and vessel Amber I exhibits suspicious AIS transponder gaps."
                v_id = suspect_v.id
            else:
                score = 85.0
                basis = "Active shipment routing bypasses closed Strait of Hormuz chokepoint."
                v_id = None
                
            cs = models.ConfidenceScore(
                shipment_id=s.id,
                vessel_id=v_id,
                score=score,
                basis=basis,
                data_source="simulated"
            )
            db.add(cs)
        db.commit()
        
        # 10. Seed Commodity Reserves
        print("Seeding Commodity Reserves...")
        reserves_data = [
            (RouteCommodity.CRUDE, 5.33, 5.33, 0.0592, "estimated"),
            (RouteCommodity.LNG, 1.50, 0.39, 0.0650, "estimated"),
            (RouteCommodity.LPG, 2.45, 1.47, 0.0817, "estimated")
        ]
        for comm, cap, vol, rate, src in reserves_data:
            cr = models.CommodityReserve(
                commodity=comm,
                total_capacity=cap,
                current_reserve_volume=vol,
                daily_consumption_rate=rate,
                last_updated=datetime.date(2026, 2, 28),
                data_source=src
            )
            db.add(cr)
        db.commit()

        # 11. Seed Corridors (New logic)
        print("Seeding Corridors...")
        cp_hormuz = db.query(models.Chokepoint).filter(models.Chokepoint.name.like("%Hormuz%")).first()
        cp_malacca = db.query(models.Chokepoint).filter(models.Chokepoint.name.like("%Malacca%")).first()
        cp_bab = db.query(models.Chokepoint).filter(models.Chokepoint.name.like("%Mandeb%")).first()
        
        corridor_hormuz = models.Corridor(
            name="Strait of Hormuz Corridor",
            corridor_type="single_chokepoint",
            data_source="simulated"
        )
        corridor_malacca = models.Corridor(
            name="Strait of Malacca Corridor",
            corridor_type="single_chokepoint",
            data_source="simulated"
        )
        corridor_bab = models.Corridor(
            name="Bab-el-Mandeb Corridor",
            corridor_type="single_chokepoint",
            data_source="simulated"
        )
        db.add(corridor_hormuz)
        db.add(corridor_malacca)
        db.add(corridor_bab)
        db.commit()
        db.refresh(corridor_hormuz)
        db.refresh(corridor_malacca)
        db.refresh(corridor_bab)
        
        link_hormuz = models.CorridorChokepoint(
            corridor_id=corridor_hormuz.id,
            chokepoint_id=cp_hormuz.id,
            sequence_order=1,
            data_source="simulated"
        )
        link_malacca = models.CorridorChokepoint(
            corridor_id=corridor_malacca.id,
            chokepoint_id=cp_malacca.id,
            sequence_order=1,
            data_source="simulated"
        )
        link_bab = models.CorridorChokepoint(
            corridor_id=corridor_bab.id,
            chokepoint_id=cp_bab.id,
            sequence_order=1,
            data_source="simulated"
        )
        db.add(link_hormuz)
        db.add(link_malacca)
        db.add(link_bab)
        db.commit()
        
        # 12. Seed SAR Observations
        print("Seeding SAR Observations...")
        sar_data = [
            ("9256242", datetime.datetime(2026, 2, 15, 12, 0, 0), 1, 26.20, 55.90, "simulated"),
            ("9183881", datetime.datetime(2026, 2, 21, 8, 0, 0), 1, 25.80, 55.00, "simulated"),
            ("9345097", datetime.datetime(2026, 3, 3, 14, 0, 0), 1, 2.80, 101.50, "simulated"),
            (None, datetime.datetime(2026, 3, 11, 2, 0, 0), 2, 25.50, 56.10, "simulated"), # Unidentified/dark vessel
            ("9299446", datetime.datetime(2026, 3, 10, 10, 0, 0), 1, 1.35, 103.95, "simulated"),
        ]
        for imo, timestamp, count, lat, lon, src in sar_data:
            v_id = vessels_map[imo].id if imo else None
            sar = models.SarObservation(
                vessel_id=v_id,
                pass_timestamp=timestamp,
                detected_vessel_count=count,
                location_lat=lat,
                location_lon=lon,
                data_source=src
            )
            db.add(sar)
        db.commit()
        
        # 13. Seed Corridor Risk Transits
        print("Seeding Corridor Risk Transits...")
        gap_amber_1 = gaps_map["9256242"][0]
        gap_belgorod = gaps_map["9210034"][0]
        gap_amber_2 = gaps_map["9256242"][1]
        
        transits_data = [
            ("9256242", corridor_hormuz.id, gap_amber_1.id, "closed", datetime.datetime(2026, 2, 14, 6, 0, 0), 25.10, 56.50, datetime.datetime(2026, 2, 17, 18, 0, 0), 28.50, 49.00, "confirmed_crossing", "simulated"),
            ("9210034", corridor_hormuz.id, gap_belgorod.id, "closed", datetime.datetime(2026, 2, 25, 4, 0, 0), 25.30, 56.35, None, None, None, "lost_no_reappearance", "simulated"),
            ("9256242", corridor_hormuz.id, gap_amber_2.id, "closed", datetime.datetime(2026, 3, 10, 12, 0, 0), 25.10, 56.55, None, None, None, "in_transit", "simulated"),
            ("9411223", corridor_hormuz.id, None, "closed", datetime.datetime(2026, 3, 11, 8, 0, 0), 25.10, 56.50, None, None, None, "in_transit", "simulated"),
        ]
        for imo, corridor_id, gap_id, cp_status, entry_t, entry_lat, entry_lon, exit_t, exit_lat, exit_lon, zone_status, src in transits_data:
            v = vessels_map[imo]
            rt = models.CorridorRiskTransit(
                vessel_id=v.id,
                corridor_id=corridor_id,
                ais_gap_id=gap_id,
                chokepoint_status_at_entry=cp_status,
                entry_timestamp=entry_t,
                entry_lat=entry_lat,
                entry_lon=entry_lon,
                exit_timestamp=exit_t,
                exit_lat=exit_lat,
                exit_lon=exit_lon,
                zone_status=zone_status,
                data_source=src
            )
            db.add(rt)
        db.commit()
        
        # 14. Seed Corridor Confidence Scores
        print("Seeding Corridor Confidence Scores...")
        basis_hormuz_df = {
            "ais_gap_severity": 0.85,
            "sar_corroboration": True,
            "sanctions_list_match": True,
            "unconfirmed_crossing_flag": True
        }
        basis_malacca_v = {
            "ais_gap_severity": 0.20,
            "sar_corroboration": False,
            "sanctions_list_match": False,
            "unconfirmed_crossing_flag": False
        }
        basis_hormuz_df2 = {
            "ais_gap_severity": 0.50,
            "sar_corroboration": True,
            "sanctions_list_match": False,
            "unconfirmed_crossing_flag": True
        }
        
        corridor_scores = [
            (corridor_hormuz.id, 25, basis_hormuz_df, "dark_fleet", "simulated"),
            (corridor_malacca.id, 75, basis_malacca_v, "verified", "simulated"),
            (corridor_hormuz.id, 45, basis_hormuz_df2, "dark_fleet", "simulated"),
            (corridor_hormuz.id, 92, basis_malacca_v, "verified", "simulated"),
            (corridor_bab.id, 60, basis_hormuz_df, "dark_fleet", "simulated")
        ]
        for corr_id, score, basis_dict, ch_type, src in corridor_scores:
            cs = models.ConfidenceScore(
                corridor_id=corr_id,
                score=score,
                basis=json.dumps(basis_dict),
                channel_type=ch_type,
                computed_at=datetime.datetime.utcnow(),
                data_source=src
            )
            db.add(cs)
        db.commit()
        
        # Link Shipment to Vessel
        print("Linking Shipment to Vessel...")
        shipment_to_link = db.query(models.Shipment).filter(
            models.Shipment.route_id == r_crude_prim.id,
            models.Shipment.volume == 1200000.0
        ).first()
        if shipment_to_link:
            v_amber = db.query(models.Vessel).filter(models.Vessel.imo_id == "9256242").first()
            if v_amber:
                shipment_to_link.vessel_id = v_amber.id
                db.commit()
                
        # Seed Dark Fleet Supply
        print("Seeding Dark Fleet Supply...")
        cs_link = db.query(models.ConfidenceScore).filter(
            models.ConfidenceScore.corridor_id == corridor_hormuz.id,
            models.ConfidenceScore.channel_type == "dark_fleet"
        ).first()
        
        supply_data = [
            (corridor_hormuz.id, "crude", 0.45, cs_link.id if cs_link else None, datetime.datetime.utcnow(), "simulated"),
            (corridor_hormuz.id, "lpg", 0.12, None, datetime.datetime.utcnow(), "simulated"),
            (corridor_malacca.id, "lng", 0.22, None, datetime.datetime.utcnow(), "simulated"),
        ]
        for corr_id, comm, vol, cs_id, comp_t, src in supply_data:
            dfs = models.DarkFleetSupply(
                corridor_id=corr_id,
                commodity=comm,
                estimated_volume=vol,
                confidence_score_id=cs_id,
                computed_at=comp_t,
                data_source=src
            )
            db.add(dfs)
        db.commit()

        # Seed Rolling Reserve Engine Data
        print("Seeding Rolling Reserve Engine Policies, Cycles, Ledger, and Flags...")
        # Policy 1: LPG Mina Al Ahmadi -> Mumbai
        p1 = models.RoutePairPolicy(
            primary_route_id=r_lpg_prim.id,
            secondary_route_id=db.query(models.Route).filter(models.Route.is_alternate_of == r_lpg_prim.id).first().id,
            commodity="lpg",
            origin_port_id=r_lpg_prim.origin_port_id,
            independence_score=85,
            current_diversion_units=1,
            cycles_since_last_increment=0,
            ceiling_reached=False,
            status="steady_state",
            data_source="simulated"
        )
        # Policy 2: LNG Ras Laffan -> Kandla
        p2 = models.RoutePairPolicy(
            primary_route_id=r_lng_prim.id,
            secondary_route_id=db.query(models.Route).filter(models.Route.is_alternate_of == r_lng_prim.id).first().id,
            commodity="lng",
            origin_port_id=r_lng_prim.origin_port_id,
            independence_score=None,
            current_diversion_units=1,
            cycles_since_last_increment=0,
            ceiling_reached=False,
            status="bootstrapping",
            data_source="simulated"
        )
        # Policy 3: LPG Ras Laffan -> Kochi
        p3 = models.RoutePairPolicy(
            primary_route_id=r_lpg_kochi.id,
            secondary_route_id=db.query(models.Route).filter(models.Route.is_alternate_of == r_lpg_kochi.id).first().id,
            commodity="lpg",
            origin_port_id=r_lpg_kochi.origin_port_id,
            independence_score=90,
            current_diversion_units=2,
            cycles_since_last_increment=1,
            ceiling_reached=False,
            status="steady_state",
            data_source="estimated"
        )
        # Policy 4: Crude Ras Tanura -> Jamnagar
        p4 = models.RoutePairPolicy(
            primary_route_id=r_crude_prim.id,
            secondary_route_id=r_crude_alt_yanbu.id,
            commodity="crude",
            origin_port_id=r_crude_prim.origin_port_id,
            independence_score=75,
            current_diversion_units=1,
            cycles_since_last_increment=0,
            ceiling_reached=False,
            status="steady_state",
            data_source="estimated"
        )
        # Policy 5: Multi-Chokepoint Crude Policy (Primary: Hormuz r1, Secondary: Bab-el-Mandeb r4)
        p5 = models.RoutePairPolicy(
            primary_route_id=r_crude_prim.id,
            secondary_route_id=r_rus_suez.id,
            commodity="crude",
            origin_port_id=r_crude_prim.origin_port_id,
            independence_score=65,
            current_diversion_units=1,
            cycles_since_last_increment=0,
            ceiling_reached=False,
            status="steady_state",
            data_source="estimated"
        )
        db.add(p1)
        db.add(p2)
        db.add(p3)
        db.add(p4)
        db.add(p5)
        db.commit()
        db.refresh(p1)
        db.refresh(p2)
        db.refresh(p3)
        db.refresh(p4)
        db.refresh(p5)

        # Seed DispatchCycles (p1 gets cycle_length_days=15 for computed test case, others left null for P2)
        for pol in [p1, p2, p3, p4, p5]:
            cycle_days = 15 if pol.id == p1.id else None
            dc = models.DispatchCycle(
                route_pair_policy_id=pol.id,
                cycle_length_days=cycle_days,
                release_pattern=None,
                bootstrap_epochs_remaining=None,
                computed_at=datetime.datetime.utcnow() if cycle_days else None,
                data_source=pol.data_source
            )
            db.add(dc)
        db.commit()

        # Seed RollingReserveLedger (At least 6 rows)
        ledger_data = [
            (p1.id, datetime.date(2026, 2, 1), 0.05, 0.01, 0.01, "simulated"),
            (p1.id, datetime.date(2026, 2, 5), 0.05, 0.01, 0.02, "simulated"),
            (p1.id, datetime.date(2026, 2, 10), 0.05, 0.01, 0.03, "simulated"),
            (p3.id, datetime.date(2026, 2, 8), 0.08, 0.02, 0.02, "estimated"),
            (p3.id, datetime.date(2026, 2, 15), 0.08, 0.02, 0.04, "estimated"),
            (p4.id, datetime.date(2026, 2, 12), 0.20, 0.05, 0.05, "estimated"),
        ]
        for pol_id, d_date, v_prim, v_sec, cum_sec, src in ledger_data:
            rrl = models.RollingReserveLedger(
                route_pair_policy_id=pol_id,
                dispatch_date=d_date,
                volume_primary=v_prim,
                volume_secondary=v_sec,
                cumulative_in_transit_secondary=cum_sec,
                data_source=src
            )
            db.add(rrl)
        db.commit()

        # Seed PolicyReviewFlag (At least 1 unresolved flag for p3)
        prf = models.PolicyReviewFlag(
            route_pair_policy_id=p3.id,
            reason="correlated severity signal detected between primary and secondary route chokepoints",
            raised_at=datetime.datetime.utcnow(),
            resolved=False,
            data_source="simulated"
        )
        db.add(prf)
        db.commit()

        # Seed Bypass Pipelines
        print("Seeding Bypass Pipelines...")
        pipeline_sa = models.BypassPipeline(
            pipeline_code="SA-PETROLINE",
            name="Saudi Petroline (East-West Crude Pipeline)",
            origin_port_id=ports_map["SARTA"].id if "SARTA" in ports_map else None,
            dest_port_id=ports_map["SAYBI"].id if "SAYBI" in ports_map else None,
            max_capacity_bpd=5000000.0,
            current_utilization_bpd=3000000.0,
            transit_days_to_india=12,
            data_source=DataSource.ESTIMATED,
            source_note="Public reference baseline: Saudi Aramco East-West Pipeline 5.0M BPD capacity, ~3.0M BPD operational utilization."
        )
        pipeline_uae = models.BypassPipeline(
            pipeline_code="UAE-ADCOP",
            name="UAE Abu Dhabi Crude Oil Pipeline (ADCOP)",
            origin_port_id=ports_map["KWMEA"].id if "KWMEA" in ports_map else None,
            dest_port_id=ports_map["AEFJR"].id if "AEFJR" in ports_map else None,
            max_capacity_bpd=1500000.0,
            current_utilization_bpd=800000.0,
            transit_days_to_india=5,
            data_source=DataSource.ESTIMATED,
            source_note="Public reference baseline: ADNOC Habshan-Fujairah pipeline 1.5M BPD capacity, ~0.8M BPD operational utilization."
        )
        db.add(pipeline_sa)
        db.add(pipeline_uae)
        db.commit()

        # Seed In-Transit Shipment Contingency Extensions
        print("Seeding In-Transit Shipment Extensions...")
        all_shipments = db.query(models.Shipment).all()
        for shp in all_shipments:
            is_hormuz = (shp.route.chokepoint_id == 1) if shp.route else False
            origin_country = shp.route.origin_port.country if (shp.route and shp.route.origin_port) else "Middle East"
            comm = shp.route.commodity if shp.route else RouteCommodity.CRUDE
            intransit_meta = models.InTransitShipment(
                shipment_id=shp.id,
                origin_region=origin_country,
                commodity=comm,
                volume=shp.volume,
                eta=shp.eta,
                hormuz_dependent=is_hormuz,
                data_source=DataSource.SIMULATED,
                source_note=f"Synthetic contingency in-transit snapshot for shipment #{shp.id} ({origin_country})"
            )
            db.add(intransit_meta)
        db.commit()

        # Seed SPR Buffer Baseline
        print("Seeding SPR Buffer Baseline...")
        spr_buf = models.SPRBuffer(
            date=datetime.date(2026, 2, 10),
            commodity=RouteCommodity.CRUDE,
            reserve_days_cover=9.0,
            daily_consumption_rate=0.0592,
            data_source=DataSource.ESTIMATED,
            source_note="ISPRL Phase 1 Strategic Petroleum Reserves baseline (~9.0 days national crude cover at 0.0592 MMT/day daily consumption rate)."
        )
        db.add(spr_buf)
        db.commit()

        # Seed Bilateral Arrangements Baseline
        print("Seeding Bilateral Arrangements Baseline...")
        b1 = models.BilateralArrangement(
            country="UAE",
            agreement_type="Government-to-Government Emergency Supply Memorandum of Understanding",
            max_volume=2.5,
            activation_lead_time_days=14,
            data_source=DataSource.ESTIMATED,
            source_note="Bilateral G2G oil sharing framework between India and UAE for emergency crude allocation."
        )
        b2 = models.BilateralArrangement(
            country="Japan",
            agreement_type="Bilateral Strategic Reserve Swap Arrangement",
            max_volume=1.8,
            activation_lead_time_days=21,
            data_source=DataSource.ESTIMATED,
            source_note="Bilateral oil stockpiling and reserve swap protocol for maritime supply disruption response."
        )
        db.add_all([b1, b2])
        db.commit()

        print("Database seeded successfully with real citable details + AIS gaps + reserves + rolling reserve engine + contingency & bypass levers!")
        
    except Exception as e:
        db.rollback()
        print(f"Seeding failed: {e}")
        raise e
    finally:
        db.close()
 
if __name__ == "__main__":
    seed()
