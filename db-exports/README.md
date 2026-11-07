# VetBuddy — Database Export

**Esportato il:** 2026-11-07T14:42:16.864Z
**Database:** `vetbuddy`
**Raccolte:** 53
**Documenti totali:** 725

## Contenuto

- `staff_tasks.json` — **staff_tasks** · 0 documenti · 0 KB
- `users.json` — **users** · 30 documenti · 27 KB
- `estimates.json` — **estimates** · 2 documenti · 2.3 KB
- `lab_requests.json` — **lab_requests** · 6 documenti · 11 KB
- `pet_sharing_links.json` — **pet_sharing_links** · 2 documenti · 1.6 KB
- `automation_logs.json` — **automation_logs** · 226 documenti · 75.5 KB
- `reviews.json` — **reviews** · 1 documenti · 0.4 KB
- `pilot_applications.json` — **pilot_applications** · 1 documenti · 0.6 KB
- `provisional_profiles.json` — **provisional_profiles** · 0 documenti · 0 KB
- `prescription_items.json` — **prescription_items** · 4 documenti · 1.8 KB
- `vaccines.json` — **vaccines** · 8 documenti · 2.6 KB
- `lab_integrations.json` — **lab_integrations** · 2 documenti · 1.2 KB
- `documents.json` — **documents** · 8 documenti · 858.2 KB
- `whatsapp_logs.json` — **whatsapp_logs** · 4 documenti · 1.3 KB
- `rewards.json` — **rewards** · 6 documenti · 3.3 KB
- `health_plan_assignments.json` — **health_plan_assignments** · 1 documenti · 0.6 KB
- `invitations.json` — **invitations** · 1 documenti · 0.5 KB
- `vaccinations.json` — **vaccinations** · 6 documenti · 2.7 KB
- `automation_daily_flags.json` — **automation_daily_flags** · 170 documenti · 33.6 KB
- `waitlist.json` — **waitlist** · 2 documenti · 1.1 KB
- `inventory_movements.json` — **inventory_movements** · 3 documenti · 1.2 KB
- `clinic_archive.json` — **clinic_archive** · 3 documenti · 1.3 KB
- `pet_passports.json` — **pet_passports** · 2 documenti · 1.9 KB
- `inventory.json` — **inventory** · 8 documenti · 5 KB
- `previsit_forms.json` — **previsit_forms** · 3 documenti · 1.9 KB
- `prescription_audit_events.json` — **prescription_audit_events** · 14 documenti · 5.5 KB
- `lab_price_list.json` — **lab_price_list** · 8 documenti · 2.8 KB
- `saved_events.json` — **saved_events** · 1 documenti · 0.2 KB
- `clinic_invitations.json` — **clinic_invitations** · 2 documenti · 0.7 KB
- `previsit_media_chunks.json` — **previsit_media_chunks** · 0 documenti · 0 KB
- `pets.json` — **pets** · 30 documenti · 20.1 KB
- `prescriptions.json` — **prescriptions** · 4 documenti · 4.1 KB
- `previsit_media.json` — **previsit_media** · 0 documenti · 0 KB
- `pet_travel_packs.json` — **pet_travel_packs** · 1 documenti · 0.7 KB
- `clinic_lab_connections.json` — **clinic_lab_connections** · 2 documenti · 0.7 KB
- `services.json` — **services** · 5 documenti · 2.3 KB
- `events.json` — **events** · 0 documenti · 0 KB
- `owners.json` — **owners** · 1 documenti · 0.3 KB
- `appointments.json` — **appointments** · 31 documenti · 18 KB
- `feedback.json` — **feedback** · 3 documenti · 1.7 KB
- `payment_transactions.json` — **payment_transactions** · 28 documenti · 16.4 KB
- `staff.json` — **staff** · 1 documenti · 0.5 KB
- `booking_sessions.json` — **booking_sessions** · 12 documenti · 2.4 KB
- `health_plans.json` — **health_plans** · 2 documenti · 1.8 KB
- `pet_emergency_contacts.json` — **pet_emergency_contacts** · 3 documenti · 1.1 KB
- `clinic_analytics_events.json` — **clinic_analytics_events** · 32 documenti · 12.6 KB
- `pet_qr_scan_logs.json` — **pet_qr_scan_logs** · 9 documenti · 3.2 KB
- `consents.json` — **consents** · 0 documenti · 0 KB
- `lab_reports.json` — **lab_reports** · 5 documenti · 12546.7 KB
- `treatments.json` — **treatments** · 2 documenti · 0.7 KB
- `webhook_logs.json` — **webhook_logs** · 4 documenti · 1.3 KB
- `invoices.json` — **invoices** · 6 documenti · 10.3 KB
- `messages.json` — **messages** · 20 documenti · 8 KB

## Formato

Ogni file è un array JSON di documenti. I tipi BSON sono serializzati in formato Extended JSON v2:

- `ObjectId` → `{ "$oid": "..." }`
- `Date` → `{ "$date": "ISO string" }`
- `Binary` → `{ "$binary": "base64", "$subType": n }`
- `Long` → `{ "$numberLong": "..." }`
- `Decimal128` → `{ "$numberDecimal": "..." }`

## Re-import (opzionale)

Per reimportare una collezione su un DB di destinazione:

```bash
mongoimport --uri "<MONGO_URL>" --db <DB_NAME> --collection <nome> \
  --file db-exports/<nome>.json --jsonArray
```
