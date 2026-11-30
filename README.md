# ShipSync — Phase 01

**One shipment. One digital thread.**

ShipSync (Phase 01) is a logistics control center web application designed to keep exporters, partners, and shipment stakeholders aligned on a single chronological digital thread from shipment creation through delivery.

---

## Key Features (Phase 01)

* **Role-Based Account Creation & Access Control:** Register users with assigned roles (such as **Exporter**) and sign in to access role-appropriate workspaces and shipment rooms.
* **Logistics Control Center Dashboard:** Central overview displaying key shipment metrics (**Total shipments**, **In progress**, and **Delivered**), quick shipment creation (`+ New shipment`), and **Shipment rooms** for collaborative tracking.
* **Shipment Rooms & Partner Collaboration:** Dedicated spaces per shipment where exporters and invited partners can coordinate and grant/receive access via registered email addresses.
* **Chronological Activity Timeline:** Real-time, timestamped audit trail tracking every stage of a shipment lifecycle—such as:
  1. `Shipment created`
  2. `Partners confirmed`
  3. `Documents checked`
  4. `In transit`
  5. `Delivered`
* **Manual Timeline Refresh:** On-demand refresh control to pull the latest shipment milestone updates.

---

## Application Screens

1. **Create Account (`Register`):** Account registration flow capturing user name, operational role (e.g., *Exporter*), email, and password.
2. **Logistics Control Center (`Overview` & `Shipments`):** Sidebar navigation across `Overview` and `Shipments`, summary KPI cards, and the `Shipment rooms` panel.
3. **Activity Timeline:** Vertical milestone feed showing actor attribution and exact date/time stamps for each event.

---

## Getting Started

> Update the installation and run commands below to match your project's stack (e.g., Node/React/Next.js or Python/Flask).

```bash
# 1. Clone the repository
git clone [https://github.com/shivampatil6393/ShipSync-Phase1.git](https://github.com/shivampatil6393/ShipSync-Phase1.git)

# 2. Navigate into the project directory
cd ShipSync-Phase1

# 3. Install dependencies and start the app
# Example (Node.js):
npm install
npm run dev

# Example (Python):
pip install -r requirements.txt
python app.py
