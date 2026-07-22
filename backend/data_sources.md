# Data Sources & Calculations Reference

This document cites and explains the sources and derivation methodologies for all seed data in the platform.

---

## 1. Port Coordinates & Metadata
- **Source**: National Geospatial-Intelligence Agency (NGA) World Port Index (WPI), Publication 150.
- **Access Link**: [NGA WPI Publications](https://msi.nga.mil/Publications/WPI) / [HDX WPI Mirror](https://data.humdata.org/dataset/world-port-index)
- **Data Extracted**:
  - `Main Port Name` -> `Port.name`
  - `UN/LOCODE` -> `Port.unlocode` (spaces stripped, e.g. `IN SKK` -> `INSKK`)
  - `Country Code` -> `Port.country`
  - `Latitude` -> `Port.lat`
  - `Longitude` -> `Port.lon`
- **Cleaning Note**: The entry for `Al Fujayrah` has an empty UN/LOCODE in the WPI dataset. Its standard UN/LOCODE (`AEFJR`) was manually mapped during extraction.

---

## 2. Distances (dynamic vs hardcoded)
- **Source**: `searoute` Python library (v1.6.0)
- **Access Link**: [searoute-py on GitHub](https://github.com/carlos-moura/searoute)
- **Methodology**:
  - Base routes compute the shortest sea distance between the ports using standard maritime navigation lanes.
  - Rerouting detours (e.g. Strait of Hormuz closure or Suez Canal closure) are simulated dynamically using `searoute.searoute(..., restrictions=['ormuz'])` or `restrictions=['suez']` to compute the forced detour distance.
  - If a route starts inside a blocked zone (e.g., Ras Tanura inside the Persian Gulf when Hormuz is closed), it yields `0 km` (blocked/stranded).

---

## 3. Transit Days Derivation
- **Source Assumption**: Standard oil/LNG tanker operating speed of **14 to 16 knots** (slow steaming for optimal fuel efficiency on long voyages).
- **Assumed Speed**: **14.5 knots**
- **Conversion Math**:
  - $1\text{ knot} = 1.852\text{ km/h}$
  - $14.5\text{ knots} = 26.854\text{ km/h}$
  - Daily coverage: $26.854\text{ km/h} \times 24\text{ hours} \approx 644.5\text{ km/day}$
- **Formula**:
  $$\text{transit\_days} = \frac{\text{distance\_km}}{644.5}$$

---

## 4. Strategic Reserves & Operational Buffer Stocks
- **Source**: Indian Strategic Petroleum Reserves Limited (ISPRL), Petroleum Planning and Analysis Cell (PPAC), and Oil Marketing Company (OMC) infrastructure statements.
- **Access Links**: [ISPRL Official Portal](http://www.isprl.nic.in/) / [PPAC Consumption Statistics](https://www.ppac.gov.in/)
- **Details per Commodity**:
  - **Crude Oil**:
    - **Status**: Formally named strategic reserve managed by ISPRL.
    - **Capacity & Volume**: **5.33 MMT** across Phase 1 facilities (Visakhapatnam: 1.33 MMT, Mangalore: 1.50 MMT, Padur: 2.50 MMT).
    - **Daily Consumption Rate**: **0.0592 MMT/day** (derived target consumption rate to achieve the 90-day net import cover policy).
    - **Data Source**: `estimated` (derived from 90-day cover policy target).
  - **LPG (Liquefied Petroleum Gas)**:
    - **Status**: LPG has **no dedicated strategic reserve** like crude. This represents **estimated operational buffer stock** held by state Oil Marketing Companies (IOCL, BPCL, HPCL) at terminals and bottling plants.
    - **Total Capacity**: **2.45 MMT** (representing the government's energy security target of 30 days of storage capacity).
    - **Current Volume**: **1.47 MMT** (representing the typical historical OMC operational buffer of **18 days of stock**).
    - **Daily Consumption Rate**: **0.0817 MMT/day** (derived from the PPAC monthly domestic consumption rate of ~2.45 MMT).
    - **Data Source**: `estimated`.
  - **LNG (Liquefied Natural Gas)**:
    - **Status**: LNG has **no dedicated strategic reserve** like crude. This represents **operational buffer stock** stored in regasification terminal tanks (23 tanks across India) designed for process flow, not emergency stockpiles.
    - **Total Capacity**: **1.50 MMT** (aggregate storage capacity across regasification terminals).
    - **Current Volume**: **0.39 MMT** (representing the typical operational terminal buffer covering **6 days of supply**).
    - **Daily Consumption Rate**: **0.065 MMT/day** (derived from PPAC monthly import demand of ~90 MMSCM/day).
    - **Data Source**: `estimated`.

---

## 5. Daily Charter Cost Estimates
- **Source Assumption**: Approximate average daily vessel charter rates during regional crisis scenarios (e.g., detour around chokepoints).
- **Charter Rates**:
  - **Crude Oil Tanker (VLCC)**: $50,000 USD/day
  - **LNG Carrier**: $120,000 USD/day
  - **LPG Carrier**: $80,000 USD/day
- **Formula**:
  $$\text{extra\_cost} = \text{extra\_transit\_days} \times \text{daily\_charter\_cost\_usd}$$


