SMARTGUARD IOT LAB 

http://127.0.0.1:8000/admin/
Django admin panel — browse all data
http://127.0.0.1:8000/admin/core/building/
View all 4 buildings
http://127.0.0.1:8000/admin/core/sensor/
View all sensors
http://127.0.0.1:8000/admin/core/energyreading/
Browse energy readings
http://127.0.0.1:8000/admin/core/anomalyrecord/
View anomaly records

<img width="1870" height="922" alt="anomalyrecords" src="https://github.com/user-attachments/assets/1a88cc53-817f-4b4f-a86e-905d22801004" />

<img width="1902" height="959" alt="buildings" src="https://github.com/user-attachments/assets/f709de5c-0bdc-4912-8816-fdcc3e00e7f3" />
<img width="1827" height="917" alt="sensors" src="https://github.com/user-attachments/assets/0df1839a-a166-4ba2-aeae-705b9927d932" />
<img width="1903" height="943" alt="energyreading" src="https://github.com/user-attachments/assets/8b193521-952f-4a20-a31b-0e9eb9f6bfd9" />
<img width="1379" height="714" alt="smarguard2" src="https://github.com/user-attachments/assets/5c1722e1-a038-490e-8122-08451f7a7e57" />


Q1 — Highest spikes: The Refrigeration Cluster in Metro Commercial Center has the worst spike ratio at 1.062× rated capacity. The residential Water Heater also exceeds its rating at 1.035×, making it the biggest residential fire risk.
Q2 — Riskiest periods: 11:00–12:00 is the danger window with a 5% overload rate and maximum recorded power of 203 kW. Anomaly detections peak at 10:00 and 13:00, flanking the midday peak.
Q3 — Anomaly variation: Commercial buildings have the most anomalies per sensor (1.40) and the most critical faults. Government buildings have a 0% resolution rate — a maintenance process problem. Residential buildings have the fewest and mildest anomalies.
Q4 — Power factor vs faults: The correlation is weak in this 30-day simulated dataset (PF gap of only 0.0018). The 0.70–0.80 bucket shows a slightly higher fault reading rate. A longer real-world observation window would reveal a stronger correlation.
Q5 — Alert effectiveness: Alerted cases save 2.15× more energy per resolved anomaly (9.95 kWh vs 4.62 kWh). The single highest-severity alerted fault saved 15.65 kWh alone — confirming early alerts on serious faults deliver the biggest return.
